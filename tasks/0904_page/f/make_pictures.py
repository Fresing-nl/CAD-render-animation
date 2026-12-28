"""Task 0904f: the pictures of the owner's page. ``~/venv/bin/python make_pictures.py <group> …`` (groups: see ``GROUPS``; no
name = all, one after the other). Needs bpy as a module, no app window."""

import sys
import time

from scene import *  # noqa: F401,F403
from scene import HERE

IMG = HERE / "img"
IMG.mkdir(exist_ok=True)
Z = Vector((0, 0, 1))


def gate(o, x=0.0, more=lambda f: True):
    return min((f for f in o.frames if more(f)), key=lambda f: abs(f.p[0] - x))


def by(f, back, side, high, to_z, lens, ahead=0.0, to_side=0.0):
    """The camera ``back`` m before a gate and ``side`` m to its left, looking at the gate."""
    p, a, n = Vector(f.p), Vector(f.a), Vector(f.n)
    look(bpy.context.scene, p - a * back + n * side + Z * high, p + a * ahead + n * to_side + Z * to_z, lens)


def put(net, wire, **kw):
    sc = fresh(**kw)
    rails.put(sc, net)
    return sc, RB.put(sc, wire)


def snap(sc, name, small=False, grey=False):
    t = time.time()
    shoot(sc, IMG / f"{name}.jpg", *((640, 400, 40) if small else (1200, 750, 40)), grey=grey)
    print(name, round(time.time() - t, 1), flush=True)


def kinds(names):
    for k in names:
        country = {"nl": "NL", "de": "DE", "be": "BE", "fr": "FR", "uk": "GB", "us": "US"}.get(k[:2], "NL")
        if k.startswith("tram"):
            net = N.Net("NL", (N.Track("t1", ((-150, 0), (150, 0)), use="tram"), N.Track("t2", (), beside=("t1", 3.0), use="tram")))
            sc, o = put(net, W.Wire(kind=k), low=-0.02)
        else:
            sc, o = put(double(country, use="high_speed" if k == "nl_fast" else "main", long=700, type="" if k == "nl_fast" else ""), W.Wire(kind=k))
        by(gate(o), 15.0, -5.0, 1.7, 4.6, 25, 0.0, 1.6)
        snap(sc, f"kind_{k}", True)


def main_():
    sc, o = put(double("NL", long=900), W.Wire())
    f = gate(o)
    by(f, 26, -3.4, 1.8, 4.4, 27, 0, 2.0)
    snap(sc, "main_eye")
    snap(sc, "main_grey", grey=True)
    by(f, 5.0, 1.0, 5.2, 6.6, 34, 0, 1.4)
    snap(sc, "main_arm")
    p, n, a = Vector(f.p), Vector(f.n), Vector(f.a)
    foot = p + n * f.posts[-1]
    look(sc, foot - n * 2.2 - a * 2.6 + Z * 1.3, foot + Z * 0.55, 32)
    snap(sc, "main_foot")


def german():
    sc, o = put(double("DE", long=900), W.Wire())
    f = gate(o)
    by(f, 6.5, 0.4, 4.4, 6.4, 27, 0, -1.6)
    snap(sc, "arm_close")
    by(f, 24, -6.5, 1.8, 4.4, 27, 0, 1.0)
    snap(sc, "arm_grey", grey=True)


def ends():
    sc, o = put(double("NL", long=1700), W.Wire())
    f, e = next((f, e) for f in o.frames for e in f.ends if abs(f.p[0]) < 800)
    post = Vector(o.post_at(f, e[0]))
    c, a, n = Vector(e[3]), Vector(f.a), Vector(f.n)
    out = n * (1 if (post - Vector(f.p)) @ n > 0 else -1)
    look(sc, post + out * 6.5 + c * 5.0 + Z * 2.2, post + c * 0.3 + Z * 4.4, 28)
    snap(sc, "weights")


def turnout():
    net = double("NL", long=900)
    net, *_ = M.crossover(net, "t1", "t2", 330)
    sc, o = put(net, W.Wire())
    i = next(p for p in o.paths if p.parent[0] is not None)
    f = o.frames[i.sup[0][1]]
    by(f, 24, -5.5, 2.0, 4.2, 27, 10, 2.5)
    snap(sc, "turnout")
    by(f, 7.0, 0.3, 4.6, 6.2, 30, 0, 0.8)
    snap(sc, "turnout_close")


def station(c, k):
    net = double(c, long=900)
    net, *_ = M.yard(net, "t1", 300.0, 4, 260.0, "right", use="side", both=False)
    sc, o = put(net, W.Wire())
    f = max((f for f in o.frames if len(f.holds) >= 5), key=lambda f: (len(f.holds), -abs(f.p[0] - 120)))
    by(f, 34, 1.9, 2.0, 5.0, 24, 0, -5.0)
    snap(sc, k)


def bend():
    net = N.Net("DE", (N.Track("t1", ((-300, 0), (0, 0), (260, 120)), use="side"), N.Track("t2", (), beside=("t1", 4.0), use="side")))
    sc, o = put(net, W.Wire())
    f = gate(o, -10)
    by(f, 32, 7.5, 3.2, 4.6, 27, 20, 2.0)
    snap(sc, "bend")


def third():
    for k in ("third_open", "third_covered"):
        net = N.Net("NL", (N.Track("t1", ((-100, 0), (100, 0)), use="metro"),))
        sc, o = put(net, W.Wire(kind=k), low=-0.45)
        look(sc, (-3.2, 4.0, 1.15), (0.6, 0.9, 0.0), 32)
        snap(sc, f"kind_{k}", True)
    net = N.Net("NL", (N.Track("t1", ((-120, 0), (120, 0)), use="metro"),))
    net, *_ = M.branch(net, "t1", 100.0, ((40, 8), (110, 8)))
    sc, o = put(net, W.Wire(kind="third_covered"), low=-0.45)
    look(sc, (-46, 5.6, 2.6), (-14, 1.0, 0.0), 32)
    snap(sc, "third_turnout")


def hand():
    sc, o = put(double("DE", long=900), W.Wire())
    f = gate(o, 60)
    i = o.frames.index(f)

    def here():
        look(sc, (f.p[0] - 80, -15, 3.0), (f.p[0], 3, 4.0), 40)
    here()
    snap(sc, "hand_1", True)
    RB.move_post(sc, i, f.auto - 22.0)
    snap(sc, "hand_2", True)
    RB.change(sc, moved=(), gone=((f.track, f.auto),))
    snap(sc, "hand_3", True)


def colours(*only):
    for c in only or ("zinc", "green", "grey"):
        sc, o = put(double("BE", long=700), W.Wire(colour=c, age="WORN" if c == "green" else "SLIGHT"))
        by(gate(o), 11.0, -4.5, 1.7, 4.3, 26, 0.0, 0.0)
        snap(sc, f"colour_{c}", True)


def air():
    net = double("NL", long=5000, bend=600)
    net, *_ = M.yard(net, "t1", 1500.0, 6, 400.0, "right", use="side", both=False)
    sc, o = put(net, W.Wire(), low=-0.62)
    look(sc, (-620, -60, 34), (-200, 10, 0), 30)
    snap(sc, "air")


# ---------------------------------------------------------------------------------------------------- a train's bow at the wire

def _bow(name="bow"):
    """A plain bow: a strip across with bent ends, two bars, a leg. Its top at z = 0."""
    import bmesh
    b = bmesh.new()

    def bar(p, q, r):
        p, q = Vector(p), Vector(q)
        geo = bmesh.ops.create_cone(b, cap_ends=True, segments=10, radius1=r, radius2=r, depth=(q - p).length)
        m = (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        m.translation = (p + q) / 2
        bmesh.ops.transform(b, matrix=m, verts=geo["verts"])
    for x in (-0.18, 0.18):
        pts = [(x, -0.92, -0.26), (x, -0.80, -0.09), (x, -0.56, -0.022), (x, 0.56, -0.022), (x, 0.80, -0.09), (x, 0.92, -0.26)]
        for p, q in zip(pts, pts[1:]):
            bar(p, q, 0.022)
    for y in (-0.4, 0.4):
        bar((-0.18, y, -0.05), (0.18, y, -0.05), 0.014)
        bar((0, y, -0.05), (-0.75, 0, -0.80), 0.016)
    bar((-0.75, 0, -0.80), (0.75, 0, -1.9), 0.035)
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    b.free()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value, s.inputs["Roughness"].default_value = (0.55, 0.05, 0.02, 1), 0.45
    me.materials.append(m)
    return me


def _set(ob, o, m):
    from mathutils import Matrix
    w = o.w.tracks["t1"].at(np.array([float(m)]))
    _off, h = o.at("t1", [m])
    M_ = Matrix([[w.ahead[0][i], w.left[0][i], w.up[0][i]] for i in range(3)]).to_4x4()
    M_.translation = Vector(w.mid[0] + w.up[0] * h[0])
    ob.matrix_world = M_
    return M_


def bow():
    sc, o = put(double("NL", long=900), W.Wire())
    me = _bow()
    f = gate(o)
    for d in np.arange(-26, 40, 9.0):
        ob = bpy.data.objects.new("bow", me)
        sc.collection.objects.link(ob)
        _set(ob, o, f.auto + d)
    by(f, 34, -1.6, 5.9, 5.35, 45, 0, 0.0)
    snap(sc, "bow")


def ride(part, of):
    sc, o = put(double("NL", long=900), W.Wire())
    ob = bpy.data.objects.new("bow", _bow())
    sc.collection.objects.link(ob)
    f = gate(o)
    out = HERE / "ride"
    out.mkdir(exist_ok=True)
    r = sc.render
    r.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 12, True
    r.resolution_x, r.resolution_y, r.use_persistent_data = 800, 450, True
    r.image_settings.file_format = "JPEG"
    for i, k in enumerate(range(int(part), 96, int(of))):
        M_ = _set(ob, o, f.auto - 42 + 0.70 * k)
        look(sc, M_ @ Vector((-3.4, 0.55, -0.42)), M_ @ Vector((3.0, 0.0, 0.25)), 26)
        if i == 0:                                         # the stones once: from up here they are a surface anyway
            rails.sync_for_render(sc)
        r.filepath = str(out / f"{k:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print("ride", part, flush=True)


GROUPS = {
    "main": main_, "german": german, "ends": ends, "turnout": turnout, "station": lambda: station("NL", "station"),
    "station_ropes": lambda: station("DE", "station_ropes"), "bend": bend, "third": third, "hand": hand, "colours": colours, "air": air,
    "bow": bow, "kinds1": lambda: kinds(("nl_portal", "nl_fast", "nl_old", "de_main")), "kinds2": lambda: kinds(("be_main", "fr_main", "uk_main", "us_main")),
    "kinds3": lambda: kinds(("tram_arm", "tram_ropes", "plain")),
}
if __name__ == "__main__":
    if sys.argv[1:2] == ["ride"]:
        ride(*sys.argv[2:4])
    else:
        for g in sys.argv[1:] or GROUPS:
            GROUPS[g]()
