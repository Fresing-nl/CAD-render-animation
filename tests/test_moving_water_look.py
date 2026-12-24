"""Task 0862c: the look of moving water – the white edge, stirred-up soil, the wet band (``core/moving_water_look.py``), an open
pipe that stands in the bed, and what of it stands in the scene (``blender/moving_water.py``, ``blender/moving_water_look.py``)."""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import moving_water as MW
from fresing_render.core import moving_water_look as L
from test_moving_water import at, box, cylinder, flat, wheel
from test_moving_water_app import blender_app, ready, site, thing, tick  # noqa: F401 - fixtures

FPS = 25


def pipe(r, t, z0, z1, n=32):
    """An open pipe: outer and inner wall, two rings."""
    a = np.arange(n) * 2 * np.pi / n
    pts = np.concatenate([np.stack([q * np.cos(a), q * np.sin(a), np.full(n, z)], 1) for q in (r, r - t) for z in (z0, z1)])
    tri = []
    for i in range(n):
        j = (i + 1) % n
        for a0, a1, b0, b1 in ((i, j, n + i, n + j), (2 * n + j, 2 * n + i, 3 * n + j, 3 * n + i), (j, i, 2 * n + j, 2 * n + i),
                               (n + i, n + j, 3 * n + i, 3 * n + j)):
            tri += [(a0, a1, b1), (a0, b1, b0)]
    return pts, np.array(tri)


def run(p, th, M, n):
    p.start([(th, M)])
    for _ in range(n):
        p.frame([(th, M)])
    return p.picture()


# ---- an open pipe in the bed ----------------------------------------------------------------------------------------

def test_an_open_pipe_in_the_bed_holds_the_river_up_like_a_solid_one():
    got = []
    for shape in (cylinder(0.4, -2, 2), pipe(0.4, 0.02, -2, 2)):
        p = flat(80, 40, 0.1, 1.0, U=1.2, manning=0.03, fps=FPS)
        z = run(p, MW.Thing(*shape, "Pile"), at(3, 2), 40)["z"]
        got.append(float(z[20, 22:26].max() - z[20, 5]))
    assert got[0] > 0.03 and got[1] > 0.8 * got[0], got


def test_an_open_pipe_over_the_bed_or_drowned_stays_water():
    for z0, z1 in ((-0.6, 2.0), (-2.0, -0.3)):           # its foot 40 cm over the bed; its top under water
        p = flat(60, 40, 0.1, 1.0, fps=FPS)
        th = MW.Thing(*pipe(0.5, 0.02, z0, z1), "Pipe")
        d = th.dip(p, th.place(at(3, 2)), None, 1 / FPS)
        assert d.T[d.T.shape[0] // 2, d.T.shape[1] // 2] < 0.05


# ---- the white edge -------------------------------------------------------------------------------------------------

def test_the_edge_is_white_where_water_piles_up_and_nowhere_in_still_water():
    p = flat(80, 40, 0.1, 1.0, U=1.6, manning=0.03, fps=FPS)
    th = MW.Thing(*cylinder(0.4, -2, 2), "Pile")
    e = L.edge(p, run(p, th, at(3, 2), 40))
    assert e.max() > 0.2 and e[20, 24:27].max() > 0.1     # before the pile
    assert e[:, :20].max() == 0 and e[:, 40:].max() == 0  # only beside it
    p = flat(80, 40, 0.1, 1.0, fps=FPS)
    assert L.edge(p, run(p, th, at(3, 2), 20)).max() == 0


def test_foam_and_mud_end_before_the_border():
    p = flat(80, 40, 0.1, 1.0)
    s = L.shore(p)
    assert s.shape == (41, 81) and s[20, 40] == 1
    assert max(s[0].max(), s[-1].max(), s[:, 0].max(), s[:, -1].max()) == 0
    assert np.abs(np.diff(s, axis=0)).max() < 0.2


# ---- soil -----------------------------------------------------------------------------------------------------------

def drive(shape, speed, soil, n=12, z=0.0):
    p = flat(80, 40, 0.1, 1.0, fps=FPS)
    th = MW.Thing(*shape, "Leg")
    film = MW.Film(p, [th], None, cloud=None)
    film.set_path({f: [at(2 + speed * f / FPS, 2, z)] for f in range(n)})
    st = L.Stirs(np.full((40, 80), soil, np.float32))
    p.start([(th, film.path[0][0])])
    out = 0.0
    for f in range(1, n):
        c = st.cloud(film, f)
        out += 0.0 if c is None else float(c.sum()) * p.dx ** 2
        p.frame([(th, film.path[f][0])])
    return out


def test_a_leg_through_the_bed_stirs_it_up_by_the_metres_it_goes():
    leg = cylinder(0.4, -2, 2)
    slow, fast = drive(leg, 1.0, 1.0), drive(leg, 2.0, 1.0)
    assert slow > 0 and fast == pytest.approx(2 * slow, rel=0.15)
    assert drive(leg, 1.0, 0.5) == pytest.approx(slow / 2, rel=0.01)
    assert drive(leg, 0.0, 1.0) == 0                      # it stands
    assert drive(leg, 1.0, 0.0) == 0                      # rock
    assert drive(box(0.8, 0.8, -0.3, 0.5), 1.0, 1.0) == 0          # it floats over the bed


def test_which_grounds_have_soil():
    kinds = ("sand", "mud", "gravel", "rock", "asphalt")
    got = [float(L.soil_of(np.eye(5)[:, k:k + 1], kinds)[0]) for k in range(5)]
    assert got[1] > got[0] > got[2] > 0 and got[3] == got[4] == 0


# ---- the wet band ---------------------------------------------------------------------------------------------------

def test_the_skin_lies_on_the_thing_only_round_the_water():
    th = MW.Thing(*cylinder(0.5, -3, 3, 48), "Pile")
    s = L.Skin(th, [at(0, 0)], 0.0, 0.0)
    r = np.hypot(s.P[:, 0], s.P[:, 1])
    assert 0 < len(s.P) < 6000 and np.all(r > 0.499) and np.all(r < 0.504)
    T = s.P[s.tri]
    assert T[..., 2].min(1).max() < L.ABOVE and T[..., 2].max(1).min() > -L.BELOW
    assert np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max() < L.FINE * 1.05
    assert not len(L.Skin(th, [None, at(0, 0, 9)], 0.0, 0.0).P)      # never at the water


def wet_of(lift, n):
    """A box that is lifted out of still water by ``lift(frame)``; its wet band, asked at every picture in turn."""
    p = flat(40, 40, 0.1, 1.0, fps=FPS)
    th = MW.Thing(*box(0.8, 0.8, -0.5, 1.5), "Box")
    path = {f: at(2, 2, lift(f)) for f in range(n)}
    p.start([(th, path[0])])
    w = L.Wet(th, L.Skin(th, path.values(), 0.0, 0.0))
    for f in range(n):
        if f:
            p.frame([(th, path[f])])
        w.look(p, (th, 0), path[f], f)
    return w, path.get


def test_a_part_stays_wet_up_to_where_the_water_was_and_dries_from_the_top():
    w, path = wet_of(lambda f: 0.0 if f < 5 else 0.3, 60)
    line = w.now(path, 59, FPS)[1]
    z = w.skin.P[:, 2]                                    # (it stood in the water up to z = 0 of its own)
    side = np.abs(np.abs(w.skin.P[:, :2]).max(1) - 0.4) < 0.01
    sunk = L.DRIES * (59 - 4) / FPS
    assert np.abs(line - np.clip(-z - sunk, -L.DEEP, None))[side & (z > -0.28)].max() < 0.03
    under = w.now(path, 59, FPS)[2]
    assert np.all(under[side & (z > -0.25)] < 0) and np.all(under[side & (z < -0.35)] > 0)


def test_a_jump_is_as_wet_as_playing():
    lift = lambda f: 0.25 * np.sin(f / 4)                 # noqa: E731
    w, path = wet_of(lift, 50)
    played = [tuple(x.copy() for x in w.now(path, f, FPS)) for f in range(50)]
    for f in (31, 7, 49):
        w.at = None
        for a, b in zip(w.now(path, f, FPS), played[f]):
            assert np.array_equal(a, b)


def test_a_wheel_that_only_rolls_past_keeps_its_skin_small():
    th = MW.Thing(*wheel(0.5, 0.3, 48), "Wheel", wheel=0.5, axle=(0, 1, 0))
    way = [at(x, 2, 0.1, lean=x / 0.5) for x in np.linspace(0, 6, 200)]
    assert 0 < len(L.Skin(th, way, 0.0, 0.0).P) < L.MOST


# ---- in the scene ---------------------------------------------------------------------------------------------------

def sheet(scene):
    from fresing_render.blender import moving_water as W
    return W.objects(scene)["river 1"].data


def layer(me, name):
    A = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[name].uv.foreach_get("vector", A)
    return A.reshape(-1, 2)


def wade(scene, pile):
    """The pile goes 3 m down the river in 24 pictures."""
    for f, x in ((1, -1.0), (24, 2.0)):
        pile.location.x = x
        pile.keyframe_insert("location", frame=f)


def shown(scene, f):
    from fresing_render.blender import moving_water as W
    scene.frame_set(f)
    W.sync(scene)
    me = W.objects(scene)["wet"].data
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    return {n: layer(sheet(scene), n) for n, _a, _b in W.LAYERS} | {"P": P, "wet": layer(me, "fr_wet") if len(P) else P}


def test_what_the_look_reads_and_a_jump_shows_what_playing_shows(site):  # noqa: F811
    scene, pile = site
    wade(scene, pile)
    tick(pile)
    rt = ready(scene)
    played = {f: shown(scene, f) for f in range(1, 25)}
    assert played[24]["fr_mix"][:, 1].max() >= 0 and played[24]["fr_df"][:, 1].max() > 0.05
    assert played[24]["fr_sc"][:, 0].max() > 0.005, "no soil stirred up"
    assert played[1]["fr_sc"][:, 0].max() == 0
    assert np.abs(played[24]["fr_uv"]).max() > 0.3        # the water's speed
    assert len(played[24]["wet"]) and played[24]["wet"][:, 0].max() > 0
    for f in (15, 3, 24, 2):
        for w in rt.areas[0].wets:
            w.at = None
        now = shown(scene, f)
        for k, v in played[f].items():
            assert np.array_equal(now[k], v), (f, k)
    # nothing white or brown on the window's border
    a = rt.areas[0]
    me = sheet(scene)
    v = np.array([q.vertex_index for q in me.loops])
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)[v]
    x0, y0, x1, y1 = a.rect
    rim = np.minimum.reduce([abs(P[:, 0] - x0), abs(P[:, 0] - x1), abs(P[:, 1] - y0), abs(P[:, 1] - y1)]) < 1e-4
    assert rim.any() and played[2]["fr_df"][rim, 1].max() == 0 and played[2]["fr_sc"][rim, 0].max() == 0


def test_mud_and_wet_parts_can_be_switched_off(site):  # noqa: F811
    from fresing_render.blender import moving_water as W
    scene, pile = site
    wade(scene, pile)
    tick(pile)
    ready(scene)
    on = shown(scene, 20)
    scene.fresing.moving_water.traces = False
    off = shown(scene, 20)
    assert not len(off["wet"]) and off["fr_sc"][:, 0].max() == 0
    assert np.array_equal(on["fr_uv"], off["fr_uv"])      # the same water
    scene.fresing.moving_water.traces = True
    again = shown(scene, 20)
    assert np.array_equal(on["wet"], again["wet"]) and np.array_equal(on["fr_sc"], again["fr_sc"])
    assert W.objects(scene)["wet"].data.materials[0] is not None


def test_a_click_goes_through_the_wet_band_to_the_part(site):  # noqa: F811
    import bpy
    from mathutils import Vector

    from fresing_render.blender import hover
    scene, pile = site
    tick(pile)
    ready(scene)
    shown(scene, 5)
    bpy.context.view_layer.update()
    from fresing_render.blender import moving_water as W
    P = np.empty(len(W.objects(scene)["wet"].data.vertices) * 3, np.float32)
    W.objects(scene)["wet"].data.vertices.foreach_get("co", P)
    z = float(P.reshape(-1, 3)[:, 2].max()) - 0.3         # near the band's top, over the water
    dg = bpy.context.evaluated_depsgraph_get()
    o, d = Vector((-1.0, 21.4, z)), Vector((0, 1, 0))
    assert scene.ray_cast(dg, o, d)[4].get("fr_moving_water") == "wet"
    assert hover.ray(scene, dg, o, d)[4] == pile


def test_drops_carry_their_speed_for_motion_blur(blender_app):  # noqa: F811
    import bpy

    from fresing_render.blender import moving_water as W
    from fresing_render.blender import moving_water_bench as MB
    from fresing_render.blender import animation
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W.forget()
    scene = bpy.context.scene
    d = MB.set_up(scene)
    animation.bake(scene, d["anim"])
    W.prepare(scene)
    scene.frame_set(80)
    W.sync(scene)
    ob = W.objects(scene)["spray"]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    geo = ob.evaluated_get(dg).evaluated_geometry()
    pc = geo.pointcloud
    n = len(pc.points)
    assert n > 200
    vel, r = np.empty(n * 3, np.float32), np.empty(n, np.float32)
    pc.attributes["velocity"].data.foreach_get("vector", vel)
    pc.attributes["radius"].data.foreach_get("value", r)
    speed = np.linalg.norm(vel.reshape(-1, 3), axis=1)
    assert 0.3 < np.median(speed) < 12
    assert r.max() / max(np.percentile(r, 5), 1e-6) > 3   # many sizes
    W.forget()
