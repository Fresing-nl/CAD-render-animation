"""Task 0866a, checked by someone who did not write it: five ships with other combinations, the page's places against the
app's. Every place is measured here by itself: a point of the thing that holds the line (the middle of a fitting, a clip, the
point of a rim, a spot on the seabed) is noted from the app, taken along with that thing on the page, and the page's line
must pass it – the END of the line must be there, not only pass by. Where the page plays the app's own moment the whole
line must be the app's, free stretches too."""

import itertools
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import ride_page as R  # noqa: E402
import sail_scenes as S  # noqa: E402
import test_flex_drawn as FD  # noqa: E402
import test_paths_at_sea_0845 as H  # noqa: E402
import test_web3d_lifting as P  # noqa: E402
from test_paths_at_sea_0845 import hoist_step  # noqa: E402,F401 - a fixture

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, flex, joints, lead_motions as LM, logic, paths,  # noqa: E402
                                    paths_sea, place, surroundings, vehicle_rig as VR, vessel_motion as VM,
                                    vessel_sail as VS, web3d)
from fresing_render.core import lead_motions as lm, web3d_env as env, web3d_lead as lead  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MM = 2.0
AFTER = (0.0, 4.9, 23.3)                    # s the ship has gone on beyond the animation's own first loop


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


# ---- set-up ---------------------------------------------------------------------------------------------------------

def load(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft") == {"FINISHED"}
    R.update()
    return sc


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def turned(sc, x, y, deg):
    """The machine moved and turned as 2 Structure > Place does."""
    root = build.model_roots(sc)[0]
    place.move(sc, [root], Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z"))
    R.update()
    return root


def ship(sc, background="SEA", ocean="CUSTOM", on=True):
    s = sc.fresing
    s.env_detail, s.background = "SIMPLE", background
    if s.sea.type != ocean:
        s.sea.type = ocean
    if ocean == "CUSTOM":
        s.sea_state = "ROUGH"
    s.vessel.enabled = on
    VM.sync(sc)
    R.update()
    assert bool(VM.effective(sc)) == on


def built(sc):
    animation.clear_keys(sc)
    animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])


def film(sc, *steps, fps="25"):
    """steps: (joint, start, seconds, to) – to in metres or radians."""
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Film", 0.0, fps
    for joint, start, dur, to in steps:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", joint, start, dur, True
        setattr(b, "to_angle" if joints.find(sc, joint).kind == "ROTATE" else "to_dist", to)
    sc.fresing.animations_index = len(sc.fresing.animations) - 1


# ---- measuring ------------------------------------------------------------------------------------------------------

def world(ob):
    return np.array(logic.world(ob), np.float64)


def page_place(page, ob, ts, t, on):
    """World -> world: from where the app has ``ob`` now to where the page has it."""
    p = page.stands_for(ob)
    G = env.vessel_matrix(page.vessel, ts, page.extras(p).get("fr_vm", "")) if page.vessel and on else np.eye(4)
    return G @ page.place(p, t) @ np.linalg.inv(world(p))


def nearest(line, q):
    return float(R.beside(line, np.asarray(q, float).reshape(-1, 3)).max())


class Hold:
    """What holds a line: ``where(line)`` gives its points in the world now (none = nothing there now)."""

    def __init__(self, ob, where, end=None, what=""):
        self.ob, self.where, self.end, self.what = ob, where, end, what


def fixed(ob, local, end=None, what=""):
    return Hold(ob, lambda line: R.put(world(ob), local)[None], end, what or ob.get(build.PROP_NAME, ob.name))


def hose_holds(item):
    return [fixed(item.a_part, item.a_point, 0, "end A"), fixed(item.b_part, item.b_point, -1, "end B")] + \
        [fixed(c.part, c.point, None, f"clip {k + 1}") for k, c in enumerate(item.clips) if not c.via]


def measure(sc, page, ob, holds, f, later, on, moving=True, seen=None):
    """{what: mm} at frame ``f`` with the sea ``later`` s on."""
    R.frame(sc, f)
    line = R.app_line(ob)
    fps = sc.render.fps / sc.render.fps_base
    t = (f - sc.frame_start) / fps if moving else 0.0
    ts = (sc.frame_start if moving else f) / fps + t + later
    assert abs(page.start - (sc.frame_start if moving else f) / fps) < 1e-6 or not page.vessel, page.start
    have = page.line(ob, ts, t, on)[0]
    skin = None if have is not None else page.line(ob, ts, t, on)[1]
    r = R.T.find_rings(R.MV.evaluated(ob))[2]
    out = {}
    for h in holds:
        q = h.where(line)
        if not len(q):
            continue
        app = nearest(line, q) if h.end is None else float(np.linalg.norm(line[h.end] - q[0]))
        assert app < 0.002, f"the app's own line is {app * 1000:.1f} mm off {h.what} at frame {f}"
        want = q if h.ob is None else R.put(page_place(page, h.ob, ts, t, on), q)
        if have is None:                    # a still hose is its mesh: a ring one radius round the point
            d = abs(float(np.linalg.norm(want[0] - skin, axis=1).min()) - r)
        else:
            d = nearest(have, want) if h.end is None else float(np.linalg.norm(have[h.end] - want[0]))
        out[h.what] = max(out.get(h.what, 0.0), d * 1000.0)
    if seen is not None and have is not None:
        seen.append((nearest(have, line) * 1000.0, float(np.linalg.norm(np.diff(have, axis=0), axis=1).sum()),
                     float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())))
    return out


def worst(got: list) -> dict:
    out = {}
    for d in got:
        for k, v in d.items():
            out[k] = max(out.get(k, 0.0), v)
    return {k: round(v, 2) for k, v in out.items()}


def settings(sc, folder, lines, frames, name, moving=True, whole=True):
    """Exports with and without the page's vessel motion; {(setting): {hold: mm}}. ``lines``() -> [(object, holds)]."""
    web3d.set_include_animation(sc, moving)
    out = {}
    for vessel in (True, False):
        R.frame(sc, frames[-1])             # (the export's frame is not the film's first)
        page = R.Page(sc, folder, vessel, moving, f"{name}{vessel:d}")
        assert bool(page.vessel) == vessel
        for what, on, later in (("on", True, AFTER), ("switched off", False, AFTER)) if vessel else (("off", True, (0.0,)),):
            got = []
            for f in frames:
                for x in later:
                    for ob, holds in lines():
                        seen = [] if what == "on" and x == 0.0 and whole else None
                        got.append(measure(sc, page, ob, holds, f, x, on, moving, seen))
                        if seen:
                            got[-1]["whole line"] = seen[0][0]
            out[what] = worst(got)
        out.setdefault("pages", []).append(page)
    print("INDEP", name, {k: v for k, v in out.items() if k != "pages"})
    return out


def right(got, limit=MM):
    bad = {k: {n: x for n, x in v.items() if x > limit} for k, v in got.items() if k != "pages"}
    assert not any(bad.values()), bad


def cable_holds(sc, it, bed=None):
    """Its wheels (the points of the app's line on the rim), its fixed ends, the seabed."""
    out = []
    for k, c in enumerate(paths._wheels(it)):
        def on_rim(line, c=c, r=paths.radius_of(it, c)):
            if 0 <= int(c.let_go_frame) <= bpy.context.scene.frame_current:
                return np.zeros((0, 3))
            W = world(c.carrier)
            m, a = R.put(W, c.centre), W[:3, :3] @ np.array(c.axis)
            a /= np.linalg.norm(a)
            d = line - m
            h = d @ a
            q = np.abs(np.linalg.norm(d - h[:, None] * a, axis=1) - r) < 0.003 + 0.005 * r
            return line[q & (np.abs(h) < max(r, 0.1))]
        out.append(Hold(c.carrier, on_rim, None, f"wheel {k + 1} {c.name}"))
    for key, at in (("a", 0), ("b", -1)):
        ob = getattr(it, key + "_part")
        if ob is not None and getattr(it, key + "_kind") == "FIXED" and not getattr(it, key + "_free_end"):
            def end(line, ob=ob, key=key, at=at):
                if 0 <= int(getattr(it, key + "_let_go_frame")) <= bpy.context.scene.frame_current:
                    return np.zeros((0, 3))
                return line[[at]]
            out.append(Hold(ob, end, at, "end " + key.upper()))
    if bed is not None:
        out.append(Hold(None, lambda line: line[line[:, 2] < bed + 0.003], None, "seabed"))
    return out


# ---- the ships ------------------------------------------------------------------------------------------------------

def test_a_hoist_whose_load_stands_still(tmp_path, hoist_step):  # noqa: F811
    """A wire from the ship's drum over two sheaves to a load marked Still; the machine moved and turned, North Sea, 30
    pictures a second, the film starting at frame 15, the page exported at its last frame; the wire shows from 2 s only."""
    sc = H.hoist(tmp_path, hoist_step)
    sc.fresing.animations[0].fps = "30"
    turned(sc, 7.0, -4.0, 25.0)
    VM.add_marks(sc, [named(sc, "LOAD")], "STILL")
    wire = paths.find(sc, "Hoist").part
    b = sc.fresing.animations[0].blocks.add()
    b.kind, b.start, b.duration = "SHOW", 2.0, 0.0
    b.target_uid, b.target_name = wire.get(build.PROP_UID, wire.name), "Hoist"
    logic.set_hidden(wire, True)
    ship(sc, ocean="NORTH_SEA")
    built(sc)
    sc.frame_start = 15

    def lines():
        it = paths.find(sc, "Hoist")
        return [(it.part, cable_holds(sc, it))]
    right(settings(sc, tmp_path, lines, (100, 200), "hoist, load still"))


def test_a_hose_with_clips_in_three_groups(tmp_path):
    """From the ship over three clips, the middle one on a Level part, to a fitting marked Still, while two joints move."""
    sc = load(tmp_path, "test_flex_hoses_a.step")
    flex.set_up_test_hoses(sc)
    while len(sc.fresing.flex):
        flex.remove(sc, 0)
    a, b = FD.hose_ab(sc)
    down = (0, 0, -1)
    clips = [FD.click(sc, at, down, n) for at, n in (((1.8, -0.36, 2.5), "BASE"), ((0.84, 0.96, 1.5), "SLIDE CARRIAGE"),
                                                   ((2.55, -0.36, 2.5), "BASE"))]
    logic.exclude([named(sc, "HYDRAULIC HOSE ARM")], True)
    flex.draw_hose(sc, [a, *clips, b], name="Clipped")
    film(sc, ("Luff", 0.0, 2.0, math.radians(15)), ("Slide", 1.0, 2.0, 0.2))
    VM.add_marks(sc, [named(sc, "SLIDE CARRIAGE")], "LEVEL")
    VM.add_marks(sc, [named(sc, "FITTING ARM")], "STILL")
    ship(sc, "DECK")
    built(sc)

    def lines():
        it = flex.find(sc, "Clipped")
        return [(it.part, hose_holds(it))]
    got = settings(sc, tmp_path, lines, (1, 30, 75), "hose, three groups")
    assert len(got["off"]) == 5, got["off"]
    right(got)


def test_a_cable_let_go_on_a_moving_ship(tmp_path):
    """The moving-part model, moved and turned, on the North Sea: before, at and after the moment its cable is let go."""
    sc = load(tmp_path, "test_moving.step")
    turned(sc, 12.0, -5.0, 20.0)
    made = paths.set_up_moving_model(sc)
    ship(sc, ocean="NORTH_SEA")
    sc.fresing.sea_depth = 15.0
    built(sc)

    def lines():
        c, w = paths.find(sc, made["cable"]), paths.find(sc, made["wire"])
        bed = surroundings.waterline(sc) + paths_sea.bottom_z(sc, c)
        return [(c.part, cable_holds(sc, c, bed)), (w.part, cable_holds(sc, w))]
    got = settings(sc, tmp_path, lines, (90, 231, sc.frame_end), "let go")
    assert "seabed" in got["off"]
    right(got)


def test_a_cable_with_parts_on_it_into_the_sea(tmp_path):
    """The parts fitted on a cable that runs into the sea sit on the page's cable as they sit on the app's."""
    sc = load(tmp_path, "test_sea.step")
    turned(sc, 12.0, -5.0, -15.0)
    made = paths_sea.set_up_test_model(sc)
    ship(sc)
    sc.fresing.sea_depth = 15.0
    built(sc)

    def lines():
        c = paths.find(sc, made["cable"])
        return [(c.part, cable_holds(sc, c, surroundings.waterline(sc) + paths_sea.bottom_z(sc, c)))]

    def fitted(page, f, later, on):
        c = paths.find(sc, made["cable"])
        R.frame(sc, f)
        t = (f - sc.frame_start) / sc.render.fps
        ts = page.start + t + later
        line, have, out = R.app_line(c.part), page.line(c.part, ts, t, on)[0], {}
        for p in (p.part for r in c.riders for p in r.parts if p.part is not None):
            app = R.put(np.array(p.matrix_world, float), R.MV.evaluated(p))
            own = np.empty(len(p.data.vertices) * 3, np.float32)
            p.data.vertices.foreach_get("co", own)
            shown = R.put(page.rigid(p, ts, t, on), own.reshape(-1, 3))
            out["on the cable"] = max(out.get("on the cable", 0.0), 1000.0 * abs(
                nearest(line, app.mean(axis=0)) - nearest(have, shown.mean(axis=0))))
            if on and page.vessel and later == 0.0:
                out["as in the app"] = max(out.get("as in the app", 0.0),
                                           1000.0 * float(np.linalg.norm(app - shown, axis=1).max()))
        return out
    frames = (1, 130, sc.frame_end)
    got = settings(sc, tmp_path, lines, frames, "sea cable")
    right(got)
    on, off = got["pages"]
    parts = {k: worst([fitted(page, f, x, go) for f in frames for x in later]) for k, page, go, later in
             (("on", on, True, AFTER), ("switched off", on, False, AFTER), ("off", off, True, (0.0,)))}
    print("INDEP parts on the sea cable", parts)
    assert all(parts.values())
    right(parts)


def test_a_hose_on_a_ship_that_sails(tmp_path):
    """The ship sails along a bent line; a hose on her goes over a clip on a part that stands still."""
    sc = S.empty()
    flex.forget()
    paths.forget()
    sc.fresing.out_folder = str(tmp_path)
    root = S.model(FD.HOSES_A)
    flex.set_up_test_hoses(sc)
    a, b = FD.hose_ab(sc)
    flex.draw_hose(sc, [a, FD.click(sc, (0.84, 0.96, 1.5), (0, 0, -1), "SLIDE CARRIAGE"), b], name="Clipped")
    S.sea(sc, "DECK", level=0.0)
    sh = VS.add(sc)
    x, y = VS.start_of(sc, sh)
    VS.set_line(sh, [(x, y), (x - 60, y), (x - 100, y + 30)])
    sh.begins = "SAILING"
    VM.add_marks(sc, [named(sc, "SLIDE CARRIAGE")], "STILL")
    S.film(sc, 6.0)
    film(sc, ("Luff", 0.0, 3.0, math.radians(12)), ("Slide", 2.0, 3.0, 0.2))
    S.no_camera(sc)
    VM.sync(sc)
    R.update()
    built(sc)
    R.frame(sc, sc.frame_end)
    assert np.linalg.norm(np.array(root.matrix_world)[:2, 3]) > 10.0
    got = settings(sc, tmp_path, lambda: [(it.part, hose_holds(it)) for it in sc.fresing.flex if not it.part.hide_render],
                   (1, 60, 126), "sailing", whole=False)      # (she stands on the page: her way is left out)
    right(got)


def nearest_point(have, want):
    kd = KDTree(len(have))
    for i, v in enumerate(have):
        kd.insert(v, i)
    kd.balance()
    return max(kd.find(v)[2] for v in want)


def test_drag_chains_to_a_bracket_that_stands_still(tmp_path):
    """The moving bracket is marked Still. (1) A chain drawn in the app (one mesh, before Build) lies in both brackets. (2) A
    CAD chain of links: where a shown link is does not depend on whether other links are hidden."""
    sc = load(tmp_path, "test_flex_chains_a.step")
    slide = named(sc, "X.ASM")
    joints.create(sc, "SLIDE", [slide], slide.matrix_world.translation.copy(), Vector((1, 0, 0)), name="X")
    logic.exclude([p for p in build.iter_parts(sc) if build.logical_parent(p) == named(sc, "CHAIN X.ASM")], True)
    R.update()
    item, _n = flex.draw_chain(sc, FD.click(sc, (-0.07, -1, 0.661), (0, 1, 0), "CHAIN BRACKET X FIXED"),
                               FD.click(sc, (-0.01, -1, 0.83), (0, 1, 0), "CHAIN BRACKET X MOVING"))
    name = item.name
    VM.add_marks(sc, [item.b_part], "STILL")
    ship(sc, "DECK")
    web3d.set_include_animation(sc, False)
    got = {}
    for vessel in (True, False):
        R.frame(sc, 77)
        page = R.Page(sc, tmp_path, vessel, False, f"drawn{vessel:d}")
        for what, on, later in (("on", True, AFTER), ("switched off", False, (0.0,))) if vessel else (("off", True, (0.0,)),):
            for x in later:
                R.frame(sc, 77)
                it, ts = flex.find(sc, name), page.start + x
                app = R.put(world(it.part), R.MV.evaluated(it.part))
                have = page.shape(it.part, ts, on)
                for end, part, at in (("A", it.a_part, it.a_point), ("B", it.b_part, it.b_point)):
                    held = app[np.linalg.norm(app - R.put(world(part), at), axis=1) < 0.03]
                    assert len(held) > 20
                    d = nearest_point(have, R.put(page_place(page, part, ts, 0.0, on), held)) * 1000.0
                    key = f"drawn, bracket {end}" + (f", {x} s later" if x else "")
                    got.setdefault(what, {})[key] = round(d, 2)

    sc = load(tmp_path, "test_flex_chains_a.step")
    R.MV._chains(sc)
    VM.add_marks(sc, [sc.fresing.flex[0].b_part], "STILL")
    ship(sc, "DECK")
    web3d.set_include_animation(sc, True)
    places = []
    for hide in (0, 8):
        animation.clear_keys(sc)
        for r in list(sc.fresing.flex[0].links)[:hide]:
            logic.set_hidden(r.obj, True)
        built(sc)
        R.frame(sc, 40)
        page = R.Page(sc, tmp_path, False, True, f"links{hide}")
        places.append({r.obj.name: page.place(r.obj, 39 / 25) for r in list(sc.fresing.flex[0].links)[8:]})
    got["off"]["shown links with 8 others hidden"] = round(1000.0 * max(
        float(np.linalg.norm(places[1][n][:3, 3] - M[:3, 3])) for n, M in places[0].items()), 2)
    print("INDEP chains", got)
    right(got)


@pytest.mark.parametrize("model", ["test_truck.step", "test_car.step"])
def test_a_vehicles_sliders_together_on_a_ship(tmp_path, model):
    """Steer, a rolling wheel and three wheels' travel, one to three at once in both orders: the app's places, 0.2 mm."""
    sc = load(tmp_path, model)
    turned(sc, 3.0, 1.0, 20.0)
    rig = VR.pick_body(sc, [max(build.iter_parts(sc), key=lambda o: math.prod(o.dimensions))])
    rig = VR.set_up(sc, rig.top, rig=rig)
    js = VR.joints_of(sc, rig)
    use = {"steer": 0.35, "1R.roll": 1.7, "1L.travel": 0.06, "2L.travel": 0.06, "2R.travel": -0.05}
    for k, to in use.items():
        LM.add(sc, k, [lm.Row(js[k].name, 0.0, to, easing="LINEAR")])
    ship(sc, "DECK")
    web3d.set_include_animation(sc, False)
    R.frame(sc, 1)
    page = R.Page(sc, tmp_path, True, False, "vehicle")
    block = page.st["lead"]
    order = [x["name"] for x in block["motions"]]
    made = {"job": page.job, "doc": page.doc, "binary": page.binary, "st": page.st}
    free = [j.name for j in js.values() if not j.follows]
    parts = VR.parts_below(rig.top)
    nodes = [P.node_of(made, o) for o in parts]
    points = [P.mesh_of(made, k)[1] for k in nodes]
    top = (0.0, "", ())
    with VM.at_rest(sc):
        for n in (1, 2, 3):
            for some in itertools.combinations(use, n):
                go = [(k, (100.0, 60.0, 85.0)[i]) for i, k in enumerate(some)]
                for moves in (go, go[::-1]) if n > 1 else (go,):
                    for x in sc.fresing.lead_motions:
                        x["position"] = 0.0
                    for j in free:
                        joints.set_value(joints.find(sc, j), 0.0)
                    for k, p in moves:
                        LM.apply(sc, sc.fresing.lead_motions[k], p, refresh=True)
                    R.update()
                    shown = lead.page_places(page.doc, page.binary, block, nodes, [(order.index(k), p) for k, p in moves])
                    for o, M, co in zip(parts, shown, points):
                        d = float(np.linalg.norm(P.put(M, co) - P.put(np.array(o.matrix_world), co), axis=1).max()) * 1000.0
                        top = max(top, (round(d, 3), o.get(build.PROP_NAME), tuple(moves)))
    print("INDEP sliders", model, top)
    assert top[0] < 0.2, top
