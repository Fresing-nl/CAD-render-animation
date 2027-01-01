"""1037m farm study. Blender as a module, metres and seconds.
Run python tools/farm_sprayers.py DIR boom [frame ...] in a fresh directory.
Repeat for sprinkler and reel, then run with DIR encode farm.mp4.
Use DIR check for the motion and flight checks without rendering.
"""
import math
from math import cos, sin, pi, radians
from pathlib import Path
import random
import subprocess
import sys
import time

import bpy
import addon_utils
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.blender import jets  # noqa: E402
from fresing_render.core import jets as J  # noqa: E402

FPS = 25
DURATION = {"boom": 5, "sprinkler": 6, "reel": 6}
CUT = {"boom": 75, "sprinkler": 50, "reel": 62}  # first frame of the second view
PRE_ROLL = 3  # seconds
R = random.Random(37)
MATS = {}
V = Vector


def rot(a, axis="Z"):
    return Matrix.Rotation(a, 3, axis)


def material(key, colour, metal=0, rough=.55, grain=0):
    m = MATS[key] = bpy.data.materials.new(key)
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*colour, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if grain:
        p = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        noise = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(p, noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 4
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        for e, value, mult in zip(ramp.color_ramp.elements, (.29, .72), (.28, 1.65)):
            e.position = value
            e.color = (*(c * mult for c in colour), 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], bs.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .42
        bump.inputs["Distance"].default_value = .08
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs[0], bs.inputs["Normal"])


def palette():
    material("tyre", (.018, .021, .023), rough=.81)
    material("tread", (.032, .034, .033), rough=.76)
    material("pipe", (.022, .028, .031), .12, .32)
    material("steel", (.104, .135, .154), .65, .34)
    material("zinc", (.53, .57, .57), .68, .31)
    material("brass", (.74, .40, .112), .69, .26)
    material("red", (.59, .035, .012), .15, .29)
    material("orange", (.91, .195, .012), .13, .33)
    material("amber", (.96, .41, .02), .1, .24)
    material("ivory", (.81, .78, .62), .1, .39)
    material("blue", (.016, .135, .33), .26, .29)
    material("glass", (.024, .077, .105), .35, .105)
    material("wood", (.205, .123, .07))
    material("soil", (.19, .095, .039), grain=7)
    material("furrow", (.105, .055, .025), grain=11)
    material("pasture", (.225, .265, .047), grain=.97)
    material("barn", (.35, .065, .027))
    for i, c in enumerate([(.078, .198, .021), (.155, .295, .035), (.31, .423, .051), (.054, .157, .025)]):
        material("leaf" + str(i), c)
        material("tree" + str(i), tuple(q * .37 + .024 for q in c), grain=2.2)


def link(name, mesh, location, parent=None):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = parent, location
    return ob


class Parts:
    """Collect rigid parts in one mesh per hinge or axle."""
    def __init__(self):
        self.v, self.f, self.colours, self.smooth = [], [], [], []

    def shape(self, verts, faces, mat, smooth=False):
        k = len(self.v)
        self.v.extend(verts)
        for f in faces:
            self.f.append(tuple(i + k for i in f))
            self.colours.append(mat)
            self.smooth.append(smooth)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        palette = list(dict.fromkeys(self.colours))
        for m in palette:
            me.materials.append(MATS[m])
        idx = {c: i for i, c in enumerate(palette)}
        me.polygons.foreach_set("material_index", np.array([idx[c] for c in self.colours], np.int32))
        me.polygons.foreach_set("use_smooth", np.array(self.smooth, bool))
        me.update()
        return me

    def make(self, name, loc=(0, 0, 0), parent=None):
        return link(name, self.mesh(name), loc, parent)

    def box(self, at, size, mat, rotation=None, taper=1):
        a, b, c = V(size) * .5
        r = rotation if rotation is not None else Matrix.Identity(3)
        p = [V(at) + r @ V((x * s, y * s, z)) for z, s in ((-c, 1.), (c, taper))
             for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))]
        self.shape(p, [(0, 3, 2, 1), (4, 5, 6, 7)] + [(i, (i+1) % 4, (i+1) % 4 + 4, i+4) for i in range(4)], mat)

    def beam(self, a, b, width, mat, depth=None):
        d = V(b) - V(a)
        self.box((V(a) + V(b)) / 2, (width, depth or width, d.length), mat, d.to_track_quat("Z", "Y").to_matrix())

    def rod(self, a, b, radius, mat, n=12, end=None):
        a, b = V(a), V(b)
        r = (b-a).to_track_quat("Z", "Y")
        p = [v + r @ V((rad*cos(i*2*pi/n), rad*sin(i*2*pi/n), 0)) for v, rad in ((a, radius), (b, end or radius)) for i in range(n)]
        self.shape(p, [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], mat, n > 8)
        self.shape(p, [range(n-1, -1, -1), range(n, 2*n)], mat)

    def line(self, pts, rad, mat, n=10):
        for a, b in zip(pts, pts[1:]):
            self.rod(a, b, rad, mat, n)

    def ring(self, at, radius, tube, mat, width=None, count=44, tilt=None):
        """Ring about the Y axis."""
        verts, faces = [], []
        for i in range(count):
            u = 2*pi*i/count
            for j in range(10):
                w = 2*pi*j/10
                s = radius + tube*cos(w)
                p = V((s*cos(u), (width or tube)*sin(w), s*sin(u)))
                verts.append(V(at) + (tilt @ p if tilt else p))
                k, l = i*10+j, i*10+(j+1) % 10
                faces.append((k, l, (l+10) % (count*10), (k+10) % (count*10)))
        self.shape(verts, faces, mat, True)


def wheel(root, loc, radius, width, farm=True):
    p = Parts()
    r, w = radius, width
    p.ring((0, 0, 0), r*.731, r*.223, "tyre", w*.51)
    p.rod((0, -w*.29, 0), (0, w*.29, 0), r*.576, "tyre", 36)
    for sign in (-1, 1):
        y = sign*w*.37
        p.rod((0, 0, 0), (0, y, 0), r*.536, "ivory", 36)
        p.ring((0, y, 0), r*.468, r*.04, "zinc")
        p.rod((0, y, 0), (0, 1.34*y, 0), r*.21, "steel", 16)
        for j in range(8):
            x, z = r*.30*cos(pi*j/4), r*.30*sin(pi*j/4)
            p.rod((x, y, z), (x, y*1.14, z), r*.029, "steel", 6)
        for j in range(26):
            t = rot(2*pi*(j+sign*.16)/26, "Y")
            p.box(t @ V((0, sign*w*.21, r*.949)), (.096*r, w*.56, r*.10), "tread",
                  t @ rot(sign*.58 if farm else .02))
    return p.make("Wheel", loc, root)


def landscape(shot):
    """Vegetable rows run along X. Leave the two tractor tramlines bare."""
    field = Parts()
    field.box((0, 0, -.17), (280, 280, .27), "pasture")
    field.box((7, 0, -.06), (110, 82, .115), "soil")
    for j in range(-65, 66):
        y = .6*(j+.5)
        height = .004 if shot == "boom" and abs(j+.5) == 1.5 else .035
        field.box((7, y, .5*height-.004), (109, .43, height), "furrow" if height < .01 else "soil", taper=.83)
    for i in range(-16, 23):
        x = i * 3
        field.box((x, 36, .65), (.12, .12, 1.32), "wood")
    for h in (.56, 1.02):
        field.box((9, 36, h), (118, .06, .105), "wood")
    # Farm buildings on the far headland
    for x, y, scale in ((-19, 45, 1), (29, 47, .83)):
        if shot != "boom" and x > 0:
            continue
        field.box((x, y, 2.5*scale), (15, 8, 5*scale), "barn")
        for side in (-1, 1):
            field.box((x, y+side*2.12, 5*scale+.85), (16, 4.85, .155), "steel", rot(-side*.424, "X"))
        field.shape([(x-7.5, y-4, 5*scale), (x-7.5, y+4, 5*scale), (x-7.5, y, 5*scale+1.8),
                     (x+7.5, y-4, 5*scale), (x+7.5, y+4, 5*scale), (x+7.5, y, 5*scale+1.8)],
                    [(0, 2, 1), (3, 4, 5)], "barn")
        for u in (-5, 0, 5):
            field.box((x+u, y-4.02, 2*scale), (3.85, .075, 4*scale), "steel")
            for v in (-2, 2):
                field.box((x+u+v, y-4.08, 2.45*scale), (.14, .14, 4.9*scale), "ivory")
        for u in (10, 14):
            field.rod((x+u, y, 0), (x+u, y, 7.5), 1.85, "zinc", 24)
            field.rod((x+u, y, 7.5), (x+u, y, 8.8), 1.91, "steel", 24, .12)
            for h in range(1, 8):
                field.rod((x+u, y, h), (x+u, y, h+.036), 1.87, "steel", 24)
    field.make("Field and barns")

    # A small set of reusable blocks of leaves with curved, tapered blades.
    blocks = []
    for _ in range(4):
        patch = Parts()
        for i in range(15):
            base = V((i*.32+R.uniform(-.03,.03), R.uniform(-.045,.045), .025))
            for j in range(8):
                a = R.random()*pi*2
                d = V((cos(a), sin(a), 0))*R.uniform(.11, .26)
                w = V((-sin(a), cos(a), 0))*R.uniform(.024, .066)
                h = V((0, 0, R.uniform(.14, .31)))
                mid = base+d*.58+h*.88
                patch.shape([base, mid-w, mid+h*.16, mid+w, base+d+h*R.uniform(.44, 1.15)],
                            [(0, 1, 2), (0, 2, 3), (2, 1, 4), (3, 2, 4)], "leaf"+str(R.randrange(4)))
        blocks.append(patch.mesh("Rows"))
    for j in range(-54 if shot == "reel" else -30, 58):
        if shot == "boom" and abs(j+.5) == 1.5:
            continue
        if shot == "sprinkler" and abs(j+.5) < 1:
            continue
        for i in range(-6, 11):
            if shot == "reel" and abs(j+.5) < 3 and -3 <= i <= 0:
                continue
            ob = link("Crop", R.choice(blocks), (i*4.8, (j+.5)*.6, .002))
            ob.scale.z = R.uniform(.79, 1.06)
    trees = []
    for _ in range(7):
        p = Parts()
        p.rod((0, 0, 0), (0, 0, 4), .21, "wood", 8, .10)
        for _ in range(48):
            a = R.random()*2*pi
            d = R.random()*2.2
            c = V((cos(a)*d, sin(a)*d, R.uniform(3.0, 6.7)-d*.37))
            w = R.uniform(.68, 1.45)
            verts = [c + V((w*sin(pi*j/5)*cos(pi*i/4), w*sin(pi*j/5)*sin(pi*i/4), w*1.18*cos(pi*j/5)))
                     * R.uniform(.69, 1.22) for j in range(6) for i in range(8)]
            faces = [(j*8+i, (j+1)*8+i, (j+1)*8+(i+1)%8, j*8+(i+1)%8) for j in range(5) for i in range(8)]
            p.shape(verts, faces, "tree"+str(R.randrange(4)), True)
        trees.append(p.mesh("Hedgerow"))
    for i in range(120):
        x, y = R.uniform(-75, 90), R.uniform(41, 65)
        if i < 36:
            x, y = R.choice([-52., 62.]), R.uniform(-30, 55)
        elif -28 < x < -3 or (20 < x < 46 and shot == "boom"):
            y += 14
        ob = link("Tree", R.choice(trees), (x, y, -.2))
        ob.scale = (R.uniform(.93, 1.9), R.uniform(.9, 1.4), R.uniform(.6, 1.29))


def tractor():
    p = Parts()
    p.box((1.04, 0, .86), (3.45, .79, .58), "steel")
    p.box((1.97, 0, 1.41), (2.12, 1.10, .93), "blue", taper=.88)
    p.box((2.02, 0, 1.88), (2.04, 1.03, .14), "blue", taper=.88)
    p.box((3.01, 0, 1.39), (.11, .96, .69), "tyre")
    for j in range(10):
        p.box((3.073, 0, 1.13+j*.055), (.035, .87, .013), "steel")
    p.box((3.20, 0, .69), (.56, .93, .38), "steel")
    p.box((.13, 0, 1.41), (1.58, 1.42, .42), "blue")
    p.box((.13, 0, 2.26), (1.66, 1.43, 1.46), "glass", taper=.877)
    p.box((.13, 0, 3.03), (1.86, 1.69, .16), "blue", taper=.94)
    p.box((.13, 0, 3.125), (1.57, 1.48, .038), "ivory")
    p.rod((1.20, .58, 1.13), (1.20, .58, 2.86), .072, "pipe")
    p.rod((1.20, .58, 2.86), (1.29, .58, 2.97), .067, "pipe")
    for s in (-1, 1):
        p.box((.12, .91*s, 1.89), (1.68, .54, .12), "blue")
        p.box((-.69, .91*s, 1.72), (.15, .55, .4), "blue", rot(-.26, "Y"))
        p.box((-.79, .93*s, 1.78), (.065, .31, .12), "red")
        p.box((-.80, .75*s, 1.78), (.065, .10, .12), "amber")
        for u in (-1, 0, 1):
            p.beam((.13+u*.83, s*.72, 1.46), (.13+u*.73, s*.63, 2.99), .073, "pipe")
        p.beam((.82, s*.63, 2.84), (.96, s*1.04, 2.77), .035, "pipe")
        p.box((.96, s*1.04, 2.64), (.10, .19, .29), "pipe")
        for x in (-.81, 1.07):
            p.box((x, s*.57, 2.97), (.075, .28, .096), "ivory")
        p.box((1.90, s*.525, 1.67), (1.51, .045, .07), "ivory")
        p.box((2.16, s*.544, 1.41), (1.08, .036, .29), "pipe")
        for i in range(13):
            p.box((1.70+i*.077, s*.57, 1.405), (.016, .025, .28), "steel")
        for i in range(3):
            p.box((.99, s*(1.02-.11*i), .54+.24*i), (.45, .23, .052), "steel")
        p.rod((-.55, s*.58, 3.1), (-.55, s*.58, 3.27), .076, "amber")
        p.beam((-.22, s*.42, .54), (-1.71, s*.42, .7), .085, "steel")
        p.beam((-.70, s*.24, 1.24), (-1.54, s*.42, 1.0), .059, "steel")
    # Rear three-point carrier, tank, tie-downs, lid and suction plumbing.
    p.box((-1.42, 0, .81), (1.21, 1.95, .19), "steel")
    p.box((-1.44, 0, 1.43), (1.05, 1.84, 1.11), "orange", taper=1.09)
    p.box((-1.44, 0, 2.05), (1.145, 2., .145), "orange", taper=.82)
    p.rod((-1.44, 0, 2.11), (-1.44, 0, 2.19), .245, "pipe", 28)
    for s in (-1, 1):
        p.line([(-.84, .64*s, .87), (-.84, .64*s, 2.08), (-1.01, .64*s, 2.14),
                (-1.90, .64*s, 2.14), (-2.03, .64*s, 2.06), (-2.03, .64*s, .89)], .037, "steel")
        p.line([(-1.5, .82*s, .81), (-1.72, 1.10*s, .63), (-2.10, 1.08*s, .65), (-2.16, .6*s, .93)], .034, "pipe")
        p.beam((-2.04, .4*s, .83), (-2.04, .76*s, 1.47), .072, "blue")
        p.beam((-2.04, .76*s, 1.47), (-2.04, 2.39*s, .85), .049, "zinc")
        p.box((-2.07, s*.92, 1.22), (.10, .15, .63), "red")
        for j in range(3):
            p.box((-2.13, s*.92, .99+.19*j), (.015, .16, .071), "ivory", rot(.41*s, "X"))
    for h in (.84, 1.126):
        p.box((-2.17, 0, h), (.061, 10., .052), "blue")
    for i in range(24):
        p.beam((-2.17, -5+i*10/24, .84 if i%2 else 1.12),
               (-2.17, -5+(i+1)*10/24, 1.12 if i%2 else .84), .037, "blue")
    for y in (-4.94, -2.52, -.65, .65, 2.52, 4.94):
        p.box((-2.17, y, .99), (.092, .081, .39), "steel")
    p.rod((-2.205, -4.96, .835), (-2.205, 4.96, .835), .023, "zinc")
    for i in range(20):
        y = (i-9.5)*.5
        p.rod((-2.205, y, .85), (-2.205, y, .755), .038, "pipe")
        p.rod((-2.205, y, .78), (-2.205, y, .725), .032, "amber", 6)
    root = p.make("Tractor and mounted sprayer")
    wheels = []
    for x, r, w in [(0, .9, .48), (2.36, .62, .39)]:
        for s in (-1, 1):
            wheels.append((wheel(root, (x, s*.90, r), r, w), r))

    def pose(t):
        pos = (t-2.5)*6/3.6
        root.location.x = pos
        for ob, r in wheels:
            ob.rotation_euler.y = pos/r

    return pose


def impact_head():
    support = Parts()
    support.rod((0, 0, .01), (0, 0, 1.09), .023, "orange")
    support.line([(-8, .2, .04), (-.5, .13, .04), (0, 0, .055), (0, 0, .16)], .023, "pipe")
    for j in range(3):
        a = j*2*pi/3
        support.rod((0, 0, .79), (.48*cos(a), .48*sin(a), .01), .017, "zinc")
    for z in (.12, .79, 1.006):
        support.rod((0, 0, z), (0, 0, z+.047), .028, "blue")
    support.rod((0, 0, 1.04), (0, 0, 1.103), .022, "zinc", 6)
    support.make("Riser and tripod")
    p = Parts()
    p.rod((0, 0, -.048), (0, 0, .041), .014, "brass", 16)
    for h in (-.033, -.019, -.011, .026):
        p.rod((0, 0, h), (0, 0, h+.006), .018, "brass", 18)
    p.rod((0, 0, .04), (0, 0, .097), .006, "zinc")
    for j in range(9):
        p.ring((0, 0, .046+j*.0044), .014, .0019, "zinc", count=20, tilt=rot(pi/2, "X"))
    p.line([(-.018, 0, .014), (-.027, 0, .091), (.024, 0, .091), (.038, 0, .024)], .004, "brass")
    p.rod((-.029, 0, .003), (.057, 0, .043), .013, "brass")
    p.rod((.052, 0, .041), (.072, 0, .050), .014, "brass", 6)
    p.rod((.072, 0, .050), (.085, 0, .056), .008, "zinc")
    root = p.make("Impact sprinkler", (0, 0, 1.124))
    p = Parts()
    p.rod((0, 0, .029), (0, 0, .044), .021, "brass")
    p.beam((-.081, 0, .068), (0, 0, .036), .014, "brass", .018)
    p.beam((0, 0, .036), (.104, 0, .078), .009, "brass", .012)
    p.box((.107, 0, .068), (.019, .011, .022), "brass", rot(-.4, "Y"))
    p.rod((-.078, -.011, .066), (-.078, .011, .066), .013, "brass")
    arm = p.make("Return arm", parent=root)

    def pose(t):
        root.rotation_euler.z = radians(turn(t))
        arm.rotation_euler.z = radians(64*(sin(pi*stroke(t))**.65))

    return pose


def stroke(t):
    # The paddle is in the stream briefly each time the spring returns it.
    phase = (3*t + .065) % 1
    return max(0., (phase-.13)/.87)


def spoon(pic, way, t, d):
    """Illustrate the impact in the close view. Scatter from the spoon
    across the camera and break up the reflection on the remaining jet.
    This short splash is an illustration, separate from the throw model.
    """
    i = round(way.at(t))
    tip, forward = way.p[i], way.R[i, :, 2]
    side, up = way.R[i, :, 0], -way.R[i, :, 1]
    rng = np.random.default_rng(i)
    if not stroke(t):
        # The flat front of the spoon interrupts the continuous column.
        verts, faces, pat = pic.tube
        verts[J.SIDES:2*J.SIDES] = verts[:J.SIDES] + .016*forward
        pic.tube = verts, faces[:J.SIDES], pat
        pic.tone[d < .35, 1] = 0
        n = 195
        v = (rng.uniform(5, 9, (n, 1))*forward + rng.uniform(5, 9, (n, 1))*side
             + rng.normal(-.6, 1.45, (n, 1))*up)
        age = .013*rng.random((n, 1))**1.5
        points = tip+.015*forward+v*age-[0, 0, 4.905]*age**2
        speeds = v*.29
        width = .00026
    else:
        n = 57
        phi = rng.uniform(0, 2*pi, (n, 1))
        radial = np.cos(phi)*side + np.sin(phi)*up
        x = rng.uniform(.002, .26, (n, 1))
        points = tip+forward*x+radial*(.0017+.007*x)
        speeds = 2*forward+.25*radial
        width = .00022
    pic.P = np.vstack([pic.P, points]).astype('f')
    pic.V = np.vstack([pic.V, speeds]).astype('f')
    pic.size = np.vstack([pic.size, np.tile((width, .00017, .00035), (n, 1))]).astype('f')
    pic.tone = np.vstack([pic.tone, np.tile((0., .05, .6), (n, 1))]).astype('f')
    pic.key = np.r_[pic.key, np.arange(n, dtype=np.int32)+5000000]


def turn(t):
    step = t*3
    return -27+5*(math.floor(step) + float(J._smooth(step % 1, 0., .19)))


def gun_angle(t):
    return -12 + 4*t


def reel():
    # Keep the reel parked. Water feeds the hollow spindle from the far side.
    trailer = Parts()
    for s in (-1, 1):
        y = s*.96
        trailer.box((0, y, .53), (3.40, .15, .16), "red")
        trailer.beam((-1.58, y, .53), (-2.96, 0, .48), .12, "red")
        for a in (-1, 1):
            trailer.beam((1.29*a, y, .54), (0, y, 1.94), .13, "red")
            trailer.beam((1.56*a, y, .64), (1.72*a, 1.16*s, .08), .093, "zinc")
            trailer.box((1.72*a, 1.16*s, .055), (.43, .29, .065), "steel")
        trailer.rod((0, y, 1.84), (0, y*1.14, 1.84), .183, "steel", 24)
        trailer.box((1.73, y, .58), (.12, .13, .52), "red")
    for x in (-1.54, 1.73):
        trailer.box((x, 0, .65), (.089, 2.03, .097), "red")
    trailer.line([(0, 1.06, 1.84), (0, 1.32, 1.84), (-.38, 1.32, .19),
                  (-1.35, 1.32, .074), (-6, 2, .07)], .062, "pipe")
    trailer.ring((-3.10, 0, .48), .11, .047, "steel", tilt=rot(pi/2, "X"))
    trailer.rod((1.73, -.97, .35), (1.73, .97, .35), .057, "zinc")
    trailer.rod((0, -1.32, .45), (0, 1.32, .45), .09, "steel")
    trailer.box((-.36, -1.09, 1.23), (.46, .22, .58), "orange")
    trailer.box((-.36, -1.21, 1.29), (.32, .022, .17), "pipe")
    root = trailer.make("Reel trailer", (-7.5, 0, 0))
    p = Parts()
    p.rod((0, -.81, 0), (0, .81, 0), 1.18, "tyre", 64)
    for s in (-1, 1):
        for i in range(10):
            p.ring((0, .798*s, 0), .345+i*.092, .045, "pipe", count=64)
    for i in range(-8, 9):
        p.ring((0, i*.094, 0), 1.26, .052, "pipe", width=.046, count=72)
    for s in (-1, 1):
        wheel(root, (0, 1.21*s, .45), .45, .32, False)
        y = .86*s
        p.ring((0, y, 0), 1.40, .055, "orange", count=72)
        p.ring((0, y, 0), 1.32, .024, "zinc", count=72)
        for i in range(12):
            a = i*pi/6
            p.beam((0, y, 0), (1.40*cos(a), y, 1.40*sin(a)), .092, "orange")
        p.rod((0, .80*s, 0), (0, .92*s, 0), .32, "orange", 36)
    drum = p.make("Wound hose", (0, 0, 1.84), root)
    p = Parts()
    p.line([(0, 0, .58), (.69, 0, .56), (1.75, 0, .45), (2.65, 0, .19), (3.45, 0, .054)], .047, "pipe")
    p.make("Off the bottom of the drum", parent=root)
    p = Parts()
    p.rod((0, 0, 0), (1, 0, 0), .047, "pipe")
    hose = p.make("Hose pulled in", (-4.05, 0, .054))
    p = Parts()
    p.rod((0, -.62, .31), (0, .62, .31), .065, "steel")
    for s in (-1, 1):
        p.beam((0, .46*s, .31), (-1.4, .11*s, .28), .065, "red")
        p.beam((0, .46*s, .31), (0, 0, 1.28), .041, "zinc")
        p.beam((-1.12, .17*s, .28), (0, 0, 1.22), .04, "zinc")
    p.line([(-1.85, 0, .054), (-1.42, 0, .12), (-.87, 0, .4), (-.63, 0, .43)], .047, "pipe")
    p.rod((-.81, 0, .41), (-.58, 0, .43), .084, "brass", 8)
    p.line([(-.69, 0, .43), (-.12, 0, .43), (0, 0, .55), (0, 0, 1.52)], .056, "zinc")
    for z in (.55, 1.19, 1.36):
        p.rod((0, 0, z), (0, 0, z+.061), .103, "red", 20)
    cart = p.make("Rain gun carriage")
    wheels = [(wheel(cart, (0, s*.6, .31), .31, .178, False), .31) for s in (-1, 1)]
    for s in (-1, 1):
        wheels.append((wheel(cart, (-1.37, s*.19, .16), .16, .11, False), .16))
    p = Parts()
    p.rod((-.07, 0, -.031), (.54, 0, .24), .08, "zinc", 24, .047)
    p.rod((.51, 0, .227), (.69, 0, .307), .054, "brass", 16, .026)
    p.rod((0, 0, -.076), (0, 0, .06), .097, "steel", 24)
    p.rod((.23, -.09, .11), (.23, .09, .11), .084, "red", 18)
    p.line([(-.21, 0, .127), (.23, 0, .245), (.65, 0, .423), (.774, 0, .402)], .021, "steel")
    p.rod((-.28, 0, .105), (-.14, 0, .15), .058, "red")
    p.rod((.23, 0, .12), (.23, 0, .263), .032, "zinc")
    gun = p.make("Rain gun", (0, 0, 1.493), cart)

    def pose(t):
        pos = -.025*t
        cart.location.x = pos
        gun.rotation_euler.z = radians(gun_angle(t))
        drum.rotation_euler.y = -pos/1.26
        hose.scale.x = 2.2+pos
        for ob, r in wheels:
            ob.rotation_euler.y = pos/r

    return pose


class Boom(J.Spec):
    @property
    def outlets(self):
        # Example geometry. The road truck has closer outlets.
        return 20


CROP = .19


class Rain:
    """Follow small groups shed along the jet, including spray off the arm.

    Sample the moving jet once per release, at its own time and direction.
    The spread, drag and proportion of fine water are visual estimates.
    """
    def __init__(self, run):
        paths, hits = run.paths, run.hits
        gun = run.spec.kind == "MONITOR"
        self.gun = gun
        self.scale = 2.7 if gun else 1.
        rate = 3200 if gun else 3600
        rng = np.random.default_rng(1037)
        n = round(rate*(paths.way.E-1)/FPS)
        self.sent = sent = (np.arange(n)+rng.random(n))/rate
        ray = rng.integers(0, paths.R, n)
        flight, _ = hits.met(sent*FPS, ray)

        # The impact arm knocks some water down near the stand. Further
        # along, groups break off continuously, retaining forward speed.
        near = rng.random(n) < (.09 if gun else .15)
        off = flight*.89*rng.random(n)**1.55
        off[near] = .001
        at = paths.index(sent, off)
        self.start = paths.look(paths.P, ray, at)
        v = paths.look(paths.V, ray, at)
        self.release = sent+off
        self.slow = rng.uniform(.22, .54, n) * (1.22 if gun else 1.)
        self.slow[near] *= .64
        spread = rng.normal(size=v.shape)*[1.2, 1.2, .92]
        retain = rng.uniform(.47, .98, n)
        retain[near] = rng.uniform(.03, .55, near.sum())
        spread[near, 2] -= 2.
        self.v = v*retain[:, None]+spread
        # Find first contact on the descending part of each trajectory.
        lo, hi = np.zeros(n), np.full(n, 8.)
        for _ in range(18):
            mid = (lo+hi)*.5
            above = self.fly(slice(None), mid)[0][:, 2] > CROP
            lo, hi = np.where(above, mid, lo), np.where(above, hi, mid)
        self.land = self.release+hi
        self.hit, _ = self.fly(slice(None), hi)
        self.rnd = rng.random(n)

    def fly(self, i, age):
        return J._drift(self.start[i], self.v[i], age, self.slow[i], J.G, (0., 0., 0.))

    def draw(self, pic, t):
        i = np.flatnonzero((self.release <= t) & (self.land > t))
        close = self.gun and t < PRE_ROLL + CUT["reel"]/FPS
        if close:
            i = i[i % 2 == 0]
        age = t-self.release[i]
        p, v = self.fly(i, age)
        # Expose the falling drops for 1/67 s. The shared drawing uses
        # 1/600 s for the much faster core. Keep the trajectories intact.
        rnd = self.rnd[i]
        radius = self.scale*(.017+.019*rnd)
        size = np.column_stack((.0008+.0006*rnd, radius, radius*.8))
        tone = np.column_stack((np.ones(len(i)), .006+.012*rnd, rnd))
        pic.P = np.vstack((pic.P, p)).astype('f')
        pic.V = np.vstack((pic.V, v*9)).astype('f')
        pic.size = np.vstack((pic.size, size)).astype('f')
        pic.tone = np.vstack((pic.tone, tone)).astype('f')
        pic.key = np.r_[pic.key, i+14000000].astype(np.int32)
        # A fraction of the unresolved small drops catches the light.
        fine = (i % (80 if close else 22) == 0) & (age > .06)
        cards = np.column_stack((self.scale*(.13+.20*rnd), .13+.17*rnd, rnd))
        pic.puffs = tuple(np.vstack((a, b[fine])).astype('f') for a, b in zip(pic.puffs, (p, cards)))


class WetField:
    """A world-space texture shared by soil and leaves. Only actual arrivals
    contribute, so the darkened strip stays put when the nozzle turns.
    """
    N = 256

    def __init__(self, run):
        gun = run.shot == "reel"
        self.span, self.x = (64., 18.) if gun else (32., 0.)
        age = run.hits.age
        self.when = (np.arange(len(age))[:, None]/FPS+age).ravel()
        xy = run.hits.at[:, :, :2].reshape(-1, 2)
        if run.rain:
            self.when = np.r_[self.when, run.rain.land]
            xy = np.vstack((xy, run.rain.hit[:, :2]))
        cell = np.floor(((xy-[self.x, 0])/self.span+.5)*self.N).astype(int)
        self.index = cell[:, 0]+cell[:, 1]*self.N
        assert cell.min() >= 0 and cell.max() < self.N
        # Blur across the small patch represented by each group of drops.
        self.kernel = np.exp(-.5*(np.arange(-5, 6)/1.6)**2)
        self.kernel /= self.kernel.sum()
        self.gain = {"boom": .97, "reel": .32, "sprinkler": .73}[run.shot]

    def coverage(self, t):
        a = np.bincount(self.index[self.when <= t], minlength=self.N**2).reshape(self.N, self.N)
        for axis in (0, 1):
            a = np.apply_along_axis(np.convolve, axis, a, self.kernel, "same")
        return 1-np.exp(-self.gain*a)

    def bind(self):
        self.textures = []
        self.image = None
        for key in ("soil", "furrow", "leaf0", "leaf1", "leaf2", "leaf3"):
            nt = MATS[key].node_tree
            link = nt.links.new
            bs = nt.nodes.get("Principled BSDF")
            p = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
            uv = nt.nodes.new("ShaderNodeVectorMath")
            uv.operation = "MULTIPLY_ADD"
            link(p, uv.inputs[0])
            uv.inputs[1].default_value = (1/self.span, 1/self.span, 0)
            uv.inputs[2].default_value = (.5-self.x/self.span, .5, 0.)
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.extension = "CLIP"
            self.textures.append(tex)
            link(uv.outputs[0], tex.inputs["Vector"])
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            link(tex.outputs[0], mix.inputs[0])
            base = bs.inputs["Base Color"]
            if base.is_linked:
                link(base.links[0].from_socket, mix.inputs[1])
            else:
                mix.inputs[1].default_value = base.default_value
            # Keep green leaves brighter than soaked soil.
            leaf = key.startswith("leaf")
            mix.inputs[2].default_value = (.42, .51, .54, 1.) if leaf else (.20, .33, .38, 1.)
            link(mix.outputs[0], base)
            rough = nt.nodes.new("ShaderNodeMath")
            rough.operation = "MULTIPLY_ADD"
            link(tex.outputs[0], rough.inputs[0])
            rough.inputs[1].default_value = -.25 if leaf else -.31
            rough.inputs[2].default_value = .55
            link(rough.outputs[0], bs.inputs["Roughness"])

    def update(self, t):
        rgba = np.ones((self.N, self.N, 4), dtype='f')
        rgba[:, :, :3] = self.coverage(t)[:, :, None]
        # Persistent Cycles can keep reading the first set of pixels when
        # a generated image is edited in place. Swap it at every frame.
        image = bpy.data.images.new("Water received", self.N, self.N, float_buffer=True)
        image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        for tex in self.textures:
            tex.image = image
        if self.image:
            bpy.data.images.remove(self.image)
        self.image = image


class FarmRun(jets._Run):
    """Match the drawn drop groups to fine tips and to the macro lens."""
    def picture(self, t):
        pic = J.picture(self.paths, self.hits, self.ground, t, 3.2 if self.spec.kind == "BAR" else 1.)
        if self.spec.kind == "BAR":
            pic.size *= (.32, .75, .47)
            pic.tone[:, 1] *= .044
            # Short exposure on this pass keeps the fine fans translucent.
            pic.V *= .42 if t < PRE_ROLL + CUT["boom"]/FPS else .62
        else:
            # Close to the lip only the continuous core is visible. Cap
            # streaks that could otherwise extend back through the fitting.
            d = np.linalg.norm(pic.P - self.way.p[round(self.way.at(t))], axis=1)
            pic.size[:, 2] = np.minimum(pic.size[:, 2], .24*d)
            pic.tone[:, 1] *= J._smooth(d, .07, .27)
            if self.spec.kind == "MONITOR":
                end = J._smooth(d, 18., 36.)
                pic.tone[:, 1] *= 1 - .70*end
                pic.size[:, 1] *= 1 + .65*end
                pic.puffs[1][:, 1] *= .66
            if self.shot == "reel" or t >= PRE_ROLL + CUT[self.shot]/FPS:
                # The thick outer plume no longer carries all the water.
                pic.tone[:, 1] *= .62
                pic.puffs[1][:, 1] *= .56
                self.rain.draw(pic, t)
            else:
                spoon(pic, self.way, t, d)
        return pic


def water(shot):
    spec = {"boom": Boom("BAR", 21.6, 2.5, 110., 10.),
            "sprinkler": J.Spec("HOSE", 14.2, 3., 3.),
            "reel": J.Spec("MONITOR", 508., 4., 2.4)}[shot]
    # Start with water already in flight, from the earlier nozzle poses.
    frames = range(-PRE_ROLL*FPS, DURATION[shot]*FPS+1)
    poses = np.tile(np.eye(4), (len(frames), 1, 1))
    for m, f in zip(poses, frames):
        t = f/FPS
        if shot == "boom":
            m[:3, 3] = ((t-2.5)*6/3.6-2.205, 0, .725)
            m[:3, :3] = J.aim(0, -90)
        elif shot == "sprinkler":
            a = radians(turn(t))
            m[:3, 3] = (.085*cos(a), .085*sin(a), 1.18)
            m[:3, :3] = J.aim(turn(t), 25)
        else:
            a = radians(gun_angle(t))
            m[:3, 3] = (-.025*t+.69*cos(a), .69*sin(a), 1.80)
            m[:3, :3] = J.aim(gun_angle(t), 24)
    run = FarmRun("Farm", spec, J.Way(poses, fps=FPS), None, down=0.)
    # Approximate the top of the crop as one landing surface.
    run.hits = J.on_plane(run.paths, CROP)
    run.ground = J.Ground(0, 0, 1., np.array([[CROP]]))
    assert np.isfinite(run.hits.at).all() and (run.hits.on == 0).all()
    print(shot, spec, "First ray lands at", run.hits.at[PRE_ROLL*FPS, 0], flush=True)
    run.shot = shot
    run.rain = None if shot == "boom" else Rain(run)
    return run


def site(scene):
    scene.world = bpy.data.worlds.new("Afternoon")
    nt = scene.world.node_tree
    bg = nt.nodes.get("Background")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (1.04, 1.43, 1.81, 1)
    ramp.color_ramp.elements[1].position = .34
    ramp.color_ramp.elements[1].color = (.235, .53, 1.04, 1)
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .64
    light = bpy.data.lights.new("Sun", "SUN")
    sun = link("Sun", light, (0, 0, 24))
    sun.rotation_euler = V((.85, .55, -.86)).to_track_quat("-Z", "Y").to_euler()
    light.energy, light.angle, light.color = 6.3, .082, (1., .825, .60)
    cam = link("Field camera", bpy.data.cameras.new("Lens"), (0, 0, 0))
    scene.camera = cam
    cam.data.clip_start = .01
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 800, 450, 100
    r.use_persistent_data, r.use_compositing = True, False
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    r.fps = FPS
    c.samples, c.use_denoising, c.max_bounces = 2, True, 1
    c.transparent_max_bounces, c.diffuse_bounces, c.glossy_bounces = 16, 0, 1
    c.denoising_prefilter = "FAST"
    c.denoising_quality = "FAST"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.36


def view(cam, shot, t):
    close = False
    if shot == "boom":
        x = (t-2.5)*6/3.6
        if t < CUT[shot]/FPS:
            eye, target, lens = (x-12, -6+t*.9, 3.25), (x-1.6, 0, 1.09), 32
        else:
            eye, target, lens = (x-4.9, -5.9, .91), (x-2.1, -3.08, .68), 49
    elif shot == "sprinkler":
        if t < CUT[shot]/FPS:
            eye, target, lens = (.06, -.50, 1.225), (.05, 0, 1.164), 51
            close = True
        else:
            eye, target, lens = (2.2, -15., 3.48), (6.32, 1.45, 1.65), 34
    elif t < CUT[shot]/FPS:
        eye, target, lens = (-12.7+t*.64, -8.6, 3.09), (-5.80, 0, 1.37), 32
    else:
        eye, target, lens = (23, -39, 10.1), (17., 0, 2.57), 24.7
    cam.location = eye
    look = V(target)-V(eye)
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = close
    cam.data.dof.focus_distance = look.length
    cam.data.dof.aperture_fstop = 16.


def render(folder, shot, frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    palette()
    site(sc)
    landscape(shot)
    pose = tractor() if shot == "boom" else impact_head() if shot == "sprinkler" else reel()
    run = water(shot)
    wet = WetField(run)
    wet.bind()
    folder.mkdir(exist_ok=True, parents=True)
    for f in frames or range(DURATION[shot]*FPS):
        dest = folder/f"{shot}{f:03}.png"
        if dest.exists():
            continue
        tic = time.perf_counter()
        t = f/FPS
        pose(t)
        view(sc.camera, shot, t)
        wet.update(t+PRE_ROLL)
        jets._show(sc, run, t+PRE_ROLL)
        sc.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        print(shot, f, round(time.perf_counter()-tic, 2), flush=True)


def encode(folder, target):
    """Add the measurements above the frame. Requires FFmpeg and DejaVu Sans."""
    filters = ["pad=800:510:0:60:color=0x102e2a"]
    paths = []

    def label(text, x, y, size, colour, start, end, bold=False):
        font = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        filters.append(f"drawtext=fontfile='/usr/share/fonts/truetype/dejavu/{font}':text='{text}':fontsize={size}:fontcolor={colour}:"
                       f"x={x}:y={y}:enable='between(n,{start},{end})'")

    shots = {
        "boom": ("Tractor boom", "20 fans   ·   50 cm apart   ·   21.6 L/min   ·   2.5 bar", "6 km/h", "Overlapping fans"),
        "sprinkler": ("Impact sprinkler", "14.2 L/min   ·   3 bar   ·   25°", "Spring return", "Turning in steps"),
        "reel": ("Hose reel and rain gun", "508 L/min   ·   4 bar   ·   24°", "90 m/h return", "Full throw"),
    }
    for i, (shot, (title, info, first, second)) in enumerate(shots.items(), 1):
        cut = CUT[shot]
        start = len(paths)
        paths.extend(folder/f"{shot}{j:03}.png" for j in range(FPS*DURATION[shot]))
        end = len(paths)-1
        green = "0xb3ed93"
        label(f"{i:02}", 16, 17, 26, green, start, end, True)
        label(title, 67, 7, 21, "white", start, end, True)
        label(info, 67, 35, 15, "0xd6e8df", start, end)
        label(first, "w-tw-17", 10, 18, green, start, start+cut-1, True)
        label(second, "w-tw-17", 10, 18, green, start+cut, end, True)
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-vcodec", "png", "-framerate", str(FPS),
           "-i", "-", "-vf", ",".join(filters), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
           "-crf", "19", "-threads", "4", "-movflags", "+faststart", str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for path in paths:
            proc.stdin.write(path.read_bytes())
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)


def check_coverage(run):
    """Check landings throughout the wide shot, including the first sweep."""
    field = WetField(run)
    before = field.coverage(0.)
    assert not before.any()
    for t in np.arange(0., DURATION[run.shot]+.25, .25)+PRE_ROLL:
        now = field.coverage(t)
        assert np.all(now >= before) and now.max() <= 1.
        assert now.sum() > before.sum()
        before = now
    if not run.rain:
        return
    rain = run.rain
    assert (rain.land > rain.release).all()
    np.testing.assert_allclose(rain.hit[:, 2], CROP, atol=.0005)
    # Compare each group with the centre line at the time it left the
    # nozzle, not the current aim. Only count impacts near that line.
    i = np.rint(run.way.at(rain.sent)).astype(int)
    reach = run.hits.at[i, 0, :2]-run.way.p[i, :2]
    delta = rain.hit[:, :2]-run.way.p[i, :2]
    sq = np.sum(reach**2, axis=1)
    along = np.sum(delta*reach, axis=1)/sq
    side = (delta[:, 0]*reach[:, 1]-delta[:, 1]*reach[:, 0])/sq
    keep = np.abs(side) < .12
    start, stop = CUT[run.shot]/FPS, DURATION[run.shot]
    times = PRE_ROLL+np.linspace(start, stop, round((stop-start)*2)+1)
    counts, _, _ = np.histogram2d(rain.land[keep], along[keep], bins=(times, np.linspace(0, 1, 11)))
    print("Closest to furthest, groups per interval", counts.astype(int))
    assert np.all(counts > 0)


def check():
    """Follow all the tips from their mount to the first point of the flight."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette()
    for shot, rig, name, local in (
        ("boom", tractor, "Tractor and mounted sprayer", [(-2.205, (9.5-i)*.5, .725) for i in range(20)]),
        ("sprinkler", impact_head, "Impact sprinkler", [(.085, 0, .056)]),
        ("reel", reel, "Rain gun", [(.69, 0, .307)]),
    ):
        pose, run = rig(), water(shot)
        check_coverage(run)
        ob = bpy.data.objects[name]
        assert run.hits.age.max() < PRE_ROLL  # pre-roll covers the whole arc
        assert np.allclose(run.hits.at[:, :, 2], CROP)
        assert run.spec.outlets == len(local)
        if shot == "boom":
            assert np.isclose(run.spec.flow / len(local), 1.08)
            assert np.ptp(run.hits.at[0, :, 1]) >= 10.
        else:
            dr = run.hits.at[:, 0, :2]-run.way.p[:, :2]
            throw = np.linalg.norm(dr, axis=1)
            lo, hi = (10, 13) if shot == "sprinkler" else (34, 39)
            assert lo < throw.min() <= throw.max() < hi
            print(f"Horizontal throw from tip {throw.min():.2f} to {throw.max():.2f} m")
        for f in range(DURATION[shot]*FPS):
            i, t = f+PRE_ROLL*FPS, f/FPS
            pose(t)
            bpy.context.view_layer.update()
            tips = np.array([ob.matrix_world @ V(p) for p in local])
            rays_per_tip = run.paths.R // len(local)
            starts = run.paths.P[i, ::rays_per_tip, 0]
            np.testing.assert_allclose(starts, tips, atol=1e-5)
            if shot == "reel":
                end = bpy.data.objects["Hose pulled in"].matrix_world @ V((1, 0, 0))
                inlet = ob.parent.matrix_world @ V((-1.85, 0, .054))
                assert (end-inlet).length < 1e-5
            pic = run.picture(t+PRE_ROLL)
            for array in (pic.P, pic.V, pic.size, pic.tone, *pic.tube, *pic.puffs):
                assert np.isfinite(array).all()
            assert len(pic.P) == len(pic.V) == len(pic.size) == len(pic.tone) == len(pic.key) > 0
            if shot == "sprinkler" and t < CUT[shot]/FPS:
                assert (len(pic.tube[1]) == J.SIDES) == (stroke(t) == 0.)
        print(shot, f+1, "frames passed")


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "check":
        check()
    elif sys.argv[2] == "encode":
        encode(folder, Path(sys.argv[3]))
    else:
        render(folder, sys.argv[2], [int(i) for i in sys.argv[3:]])
