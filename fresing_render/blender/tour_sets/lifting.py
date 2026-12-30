"""Test tour set "lifting": Lifting plan – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import (  # noqa: F401
    ALL, Build, DATA, LIFT_VIEW, MOTION, _camera, _check, _close_camera, _lifting_points, _shot, _update, _yard,
    _yard_crane, stop, tour_set)

# the invented loads of test_loads.step (task 0231), each sized for its equipment: the pump skid is the lift of the
# set, the IBC and the container stand in the yard (the container is the big crane's load, the IBC the forklift's)
LIFT_CRANE = "AT-40"

LIFT_LOAD, LIFT_LOAD_MASS = "PUMP SKID.ASM", 6.0          # t, invented ("estimate" as source)


def _skid_load(b: Build):
    """The pump skid as the Lifting plan's load: 6 t invented, CoG computed from its parts (the pump and the motor stand
    off the middle, so the CoG is not in the middle of the frame)."""
    from .. import build, lifting, logic
    part = next(o for o in logic.descendants(build.model_roots(b.scene)[0])
                if o.get(build.PROP_NAME) == LIFT_LOAD)
    ld = lifting.new_load(b.scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", LIFT_LOAD_MASS, "ESTIMATE"
    return ld


@tour_set("lifting", "Lifting plan", "test_loads.step", added="0.2.156",
          changed="0.2.709", order=580)
def build_lifting(b: Build):
    """Task 0231: a yard – an IBC on its pallet, a pump skid and a 20 ft container on the quayside – and an AT-40 on four
    crane mats behind the skid; the skid is the load. The camera looks from the other side of the skid, so the
    crane's carrier is never between the camera and the CoG (every stop checks that)."""
    import bpy

    from .. import lifting
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", LIFT_CRANE), (1.0, 7.6))
    _camera(b, LIFT_VIEW, "Tour lifting", lens=35.0, points=_lifting_points(sc))
    _shot(b, "@lifting_place")
    ld = _skid_load(b)
    _close_camera(b, lifting.cog_world(ld), 5.5, "Tour lifting CoG", view=LIFT_VIEW)
    _shot(b, "@lifting_cog")
    a = lifting.hook_to(sc, c, lifting.above_load(sc, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting hook", lens=35.0, points=_lifting_points(sc, LIFT_LOAD))
    _shot(b, "@lifting_hook")
    # task 0232: the rigging – the skid on a 4-leg chain set (its CoG off the middle: it tilts, the legs nearest the
    # CoG carry most), the empty container on the LF-20 lifting frame; the AT-40's rope reeved in its 10 falls
    ct = _container_load(b)
    sc.fresing.lifting.load_index = 0
    _rig_up(sc, ld, ct)
    _lift_rig(sc)
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting rig", lens=35.0, points=_lifting_points(sc, LIFT_LOAD))
    _shot(b, "@lifting_rig")
    _lift_spreader(sc)
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting spreader", lens=35.0, points=_lifting_points(sc, LIFT_CONTAINER))
    _shot(b, "@lifting_spreader")
    # task 0348: the skid lifted onto a set-down point beside it – the proposed steps, the checks along them
    import numpy as np

    from .. import animation
    pr = _lift_path(sc, check=False)               # the stop's set-up checks it (no Build here: the build's time)
    _camera(b, LIFT_VIEW, "Tour lifting path", lens=35.0,
            points=np.vstack([_lifting_points(sc, LIFT_LOAD), _path_points(sc, pr)]))
    _shot(b, "@lifting_path")
    _shot(b, "@lifting_ground")                # task 0852m: the same place
    # task 0349: the same lift seen from above – reach rings, exclusion zone, the mats coloured by their pressure
    _camera(b, "TOP", "Tour lifting zones", lens=35.0,
            points=np.vstack([_lifting_points(sc, LIFT_LOAD), _path_points(sc, pr), _zone_points(sc)]))
    _shot(b, "@lifting_zones")
    _shot(b, "@lifting_plan")                  # task 0412: the same lift from above, the outlines on the ground
    animation.clear_keys(sc)
    # task 0546: the IBC on a set of the Lifting gear window – a card, a swivel from the gear strip, two eyes picked
    _lift_gear(sc)
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting gear", lens=35.0, points=_gear_points(sc))
    _shot(b, "@lifting_gear")
    _lift_heave(sc)
    _update()
    _camera(b, LIFT_VIEW, "Tour lifting heave", lens=35.0, points=_heave_points(sc))
    _shot(b, "@lifting_heave")
    _own_gear(sc)                              # task 0606: the H-frame made with Make lifting gear, kept by Use once
    _update()
    _shot(b, "@lifting_own_gear")
    _lift_rest(sc)
    sc.fresing.lifting.load_index = 0


LIFT_CONTAINER, LIFT_CONTAINER_MASS = "20 FT CONTAINER.ASM", 2.3     # t: an empty 20 ft container (tare, estimate)

SKID_LEGS, SKID_CLEAR = 4.0, 4.6            # m: the skid's chain legs; the hook that far above its top

CONTAINER_LEGS, FRAME_LEGS, CONTAINER_CLEAR = 1.2, 3.0, 5.6


def _container_load(b: Build):
    from .. import build, lifting, logic
    part = next(o for o in logic.descendants(build.model_roots(b.scene)[0])
                if o.get(build.PROP_NAME) == LIFT_CONTAINER)
    ld = lifting.new_load(b.scene, [part], "Container")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", LIFT_CONTAINER_MASS, "ESTIMATE"
    return ld


def _rig_up(scene, skid, ct) -> None:
    """The gear of both loads (picked as a planner would; Hang picks nothing then)."""
    from .. import lifting_rig
    lifting_rig.find_named(scene, skid)
    skid.sling, skid.shackle = "builtin:CH8-4L-13", "builtin:SH-4.75"
    skid.leg_length = SKID_LEGS
    lifting_rig.find_named(scene, ct)
    ct.sling, ct.shackle, ct.spreader = "builtin:CH8-2L-10", "builtin:SH-3.25", "builtin:LF-20"
    ct.leg_length, ct.top_length = CONTAINER_LEGS, FRAME_LEGS


def _lift_loads(scene):
    from .. import lifting
    L = lifting.plan(scene)
    return {ld.name: ld for ld in L.loads}


def _lift_rest(scene) -> None:
    """Every load of the set back on the ground, unrigged (the stops before the rigging, and before each hang)."""
    from .. import lifting, lifting_rig
    gear = _lift_loads(scene).get(GEAR_LOAD)
    if gear is not None:                     # task 0546: the gear stop's load goes again (its CoG is in no other stop)
        from .. import gear_window
        gear_window.take_off(scene, gear)
        lifting.remove_load(scene, gear)
    for ld in _lift_loads(scene).values():
        if ld.rig_state != "NONE":
            lifting_rig.remove(scene, ld)
    heave = _lift_loads(scene).get(HEAVE_LOAD)
    if heave is not None:                    # task 0858g: the box on the passive heave unit goes too
        lifting.remove_load(scene, heave)
    scene.fresing.lifting.load_index = 0


HEAVE_LOAD = "Heave box"


def _lift_heave(scene) -> None:
    """Task 0858g: a 5 t box on a set with a passive heave unit under the hook (``gear_window.set_up_heave``), hung on
    the crane's hook."""
    from .. import gear_window, lifting, lifting_rig
    _lift_rest(scene)
    try:
        ld = gear_window.set_up_heave(scene, PATH_DOWN, HEAVE_LOAD)
    except ValueError as exc:
        _check(False, str(exc))
    L = lifting.plan(scene)
    L.load_index = list(L.loads).index(ld)
    c = L.cranes[0]
    p = lifting.above_load(scene, ld)
    p[2] += HEAVE_CLEAR - ld.clearance
    a = lifting.hook_to(scene, c, p, ld)
    _check(a.ok, f"Hook to here above the heave box: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    _update()


def _heave_points(scene):
    """The box and the gear over it up to the hook."""
    import numpy as np

    from .. import lifting
    ld = _lift_loads(scene)[HEAVE_LOAD]
    pts = []
    for ob in [ld.box] + [r.obj for r in ld.rig_objects if r.obj is not None]:
        M = np.array(ob.matrix_world)
        pts.extend((M @ np.r_[np.asarray(c, float), 1.0])[:3] for c in ob.bound_box)
    return np.array(pts)


def _check_lifting_heave(scene):
    from .. import gear_nodes, lifting_rig
    from ...core import gear_swell as SW
    ld = _lift_loads(scene).get(HEAVE_LOAD)
    _check(ld is not None, "the box is not a load")
    g = gear_nodes.graph(ld)
    nid = next((n["id"] for n in g.nodes if n["kind"] == "heave_unit"), None)
    _check(nid is not None, "no passive heave unit in the set")
    unit = SW.unit_of(g.node(nid), lifting_rig.lookup(scene))
    r = lifting_rig.result(ld)
    _check(r is not None, "the box does not hang on the hook")
    row = next((x for x in r["checks"] if x.get("check") == "Heave unit"), None)
    _check(row is not None and row["status"] == "not_checked", "the plan's row 'Heave unit' does not say not checked")
    drawn = [o.obj for o in ld.rig_objects if o.obj is not None]
    _check(any("Heave" in o.name for o in drawn), "the heave unit is not drawn")
    mass = lifting_rig.rigging_mass(ld)
    _check(mass >= unit.mass, f"the gear weighs {mass:.0f} kg: the unit alone is {unit.mass:.0f} kg")
    return f"{SW.label_of(g.node(nid))} · stroke {unit.stroke:.1f} m · gear {mass:.0f} kg"


def _hang_one(scene, name: str) -> None:
    from .. import lifting, lifting_rig
    _lift_rest(scene)
    L = lifting.plan(scene)
    ld = _lift_loads(scene)[name]
    L.load_index = list(L.loads).index(ld)
    scene.fresing.lift_film_s = 0.0            # (the stop "from the ground" sets both)
    for q in ld.points:
        q.length = 0.0
    c = L.cranes[0]
    p = lifting.above_load(scene, ld)
    p[2] += {"Pump skid": SKID_CLEAR, "Container": CONTAINER_CLEAR}[name] - ld.clearance   # the legs' room
    a = lifting.hook_to(scene, c, p, ld)
    _check(a.ok, f"Hook to here above the {name.lower()}: {a.reason}")
    lifting_rig.hang(scene, c, ld)


def _lift_rig(scene) -> None:
    _hang_one(scene, "Pump skid")


PATH_DOWN = (-3.5, 2.5, 0.0)        # m: where the skid is set down (clear of the IBC and the crane's mats)

HEAVE_CLEAR = 9.0                  # m: the hook that far above the box's top

PATH_GROUND = (200.0, 1.44)         # kPa entered for the yard; the tour's crane mats (m, square)


def _lift_path(scene, check: bool = True, first=None):
    """Task 0348: the skid on the hook, the lift to PATH_DOWN proposed and (``check``) checked, the first frame
    shown, the lift data box on. ``first``: called with the scene when the skid hangs. The proposal."""
    from .. import lifting, lifting_path
    _hang_one(scene, "Pump skid")
    if first is not None:
        first(scene)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = PATH_GROUND[0], (PATH_GROUND[1], PATH_GROUND[1])
    pr = lifting_path.propose(scene, point=PATH_DOWN)
    _check(pr.ok, f"Propose the lift: {pr.reason}")
    if check:
        lifting_path.check(scene)
        scene.frame_set(scene.frame_start)    # a still stop shows the first frame (Go there: its check)
    L.data_box = True
    _update()
    return pr


GROUND_FILM = 60.0                  # s: the film's length of the lift from the ground (task 0852m)


def _lift_ground(scene):
    """Task 0852m: the skid with one leg 30 cm shorter hangs off level; Hang it level, the lift proposed, 60 s long."""
    return _lift_path(scene, first=_lift_ground_legs)


def _lift_ground_legs(scene) -> None:
    from .. import lifting, lifting_level, lifting_rig
    ld = _lift_loads(scene)["Pump skid"]
    c = lifting.plan(scene).cranes[0]
    ld.points[0].length = lifting_rig.lengths(ld, lifting_rig.sling_of(ld))[0] - 0.3
    lifting_rig.hang(scene, c, ld)
    _check(lifting_level.tilt_of(ld) > 2.0, "the skid with one short leg hangs level")
    lifting_level.level(scene, c, ld)
    scene.fresing.lift_film_s = GROUND_FILM


def _check_lifting_ground(scene):
    from .. import lifting_film, lifting_landing, lifting_level, lifting_path, lifting_rig
    ld = _lift_loads(scene)["Pump skid"]
    tilt = lifting_level.tilt_of(ld)
    _check(tilt <= lifting_level.SAID, f"after Hang it level the skid hangs {tilt:.1f} degrees off level")
    a = lifting_path.path_anim(scene)
    own, least, now = lifting_film.numbers(a)
    _check(abs(now - GROUND_FILM) < 0.5, f"the film is {now:.1f} s long, not {GROUND_FILM:.0f}")
    was = scene.frame_current
    try:
        gaps = []
        for f in (scene.frame_start, scene.frame_end):
            scene.frame_set(f)
            g = lifting_rig.ground_gap(scene, ld, pose=lifting_rig.rest_matrix(ld))
            gaps.append(g["gap"])
            _check(abs(g["gap"]) < 0.01, f"at frame {f} the skid is {g['gap'] * 1000:.0f} mm off the ground")
    finally:
        scene.frame_set(was)
    return (f"hangs {tilt:.1f}° off level after Hang it level; {now:.0f} s, the shortest is {least:.0f} s; first and last "
            f"frame {max(map(abs, gaps)) * 1000:.0f} mm off the ground")


def _zone_points(scene):
    """Task 0349: the exclusion zone's corners on the ground (the camera sees the whole zone)."""
    import numpy as np

    from .. import lifting_zones
    d = lifting_zones.view_data(scene)
    z = d["z"] if d else 0.0
    return np.array([(x, y, z) for x, y in (d["zone"] if d else [])] or [(0.0, 0.0, 0.0)])


def _lift_zones(scene):
    """Task 0349: the lift of ``_lift_path`` checked, the reach rings, the exclusion zone and the footprint shown."""
    from .. import lifting, lifting_zones
    L = lifting.plan(scene)
    L.show_reach = L.show_zone = L.show_footprint = True
    L.show_ground = True                      # task 0660: the header's button (off by default)
    pr = _lift_path(scene)
    lifting_zones.forget()
    return pr


def _lift_plan(scene):
    """Task 0412: the lift of ``_lift_zones``, the crane's and the obstacles' outlines from above on the ground too."""
    from .. import lifting, lifting_plan
    lifting.plan(scene).show_outlines = True
    pr = _lift_zones(scene)
    lifting_plan.forget()
    return pr


def _path_points(scene, pr) -> list:
    """The hook's places along the proposed lift (the camera sees the whole path), from the steps' joint values."""
    import numpy as np

    from .. import lifting
    c = lifting.plan(scene).cranes[0]
    rig = lifting.rig_of(c)
    vals = lifting.values(scene, c)
    pts = []
    for st in [None] + list(pr.steps):
        if st is not None:
            vals.update(st.values)
        h = lifting.to_world(c, rig.hook(vals))
        pts += [tuple(h), tuple(h - np.array((0.0, 0.0, 2.0)))]
    return pts


def _lift_spreader(scene) -> None:
    _hang_one(scene, "Container")


GEAR_LOAD, GEAR_IBC, GEAR_MASS = "IBC", "IBC ON PALLET.ASM", 1.1      # t: a full 1,000 l IBC on its pallet (estimate)


def _lift_gear(scene) -> None:
    """Task 0546: the IBC as a load and its set made in the Lifting gear window (``gear_window.set_up_example``: the
    card 'Hoist + 2 legs', a swivel from the gear strip, two opposite eyes clicked, Put on the load)."""
    from .. import build, gear_window, logic
    _lift_rest(scene)
    root = build.model_roots(scene)[0]
    part = next(o for o in logic.descendants(root) if o.get(build.PROP_NAME) == GEAR_IBC)
    try:
        gear_window.set_up_example(scene, part, GEAR_LOAD, GEAR_MASS)
    except ValueError as exc:
        _check(False, str(exc))


def _own_gear(scene) -> None:
    """Task 0606: Make lifting gear – the invented H-frame read from its STEP file (door 1), its WLL typed, Use once."""
    from .. import own_gear
    _lift_rest(scene)
    own = scene.fresing.lifting.own_gear
    for i in reversed(range(len(own))):
        if own[i].name == OWN_GEAR:
            own.remove(i)
    try:
        own_gear.set_up_example(scene, DATA)
    except ValueError as exc:
        _check(False, str(exc))


OWN_GEAR = "HF-12 H-frame spreader"


def _check_own_gear(scene):
    from .. import own_gear
    s = own_gear.example_summary(scene, OWN_GEAR)
    _check(s["rows"] >= 1 and s["triangles"] > 0, f"'{OWN_GEAR}' is not kept in the project ({s['rows']} rows)")
    _check(s["top"] == 1 and s["bottom"] == 4, f"{s['top']} top and {s['bottom']} bottom points: 1 and 4 expected")
    _check(s["wll"] == own_gear.EXAMPLE_WLL, f"WLL {s['wll']} t: {own_gear.EXAMPLE_WLL} t typed")
    _check(s["objects_named"] == 0, "Use once added an object to the project (it keeps a mesh only)")
    return f"1 top · 4 bottom · {s['rows']} row, WLL {s['wll']:g} t, {s['triangles']} triangles"


def _gear_points(scene):
    """The IBC's corners and the hoist over it (the camera sees the gear hanging from it)."""
    import numpy as np

    from .. import lifting
    ld = _lift_loads(scene)[GEAR_LOAD]
    pts = []
    for ob in lifting.load_parts(ld) + [r.obj for r in ld.rig_objects if r.obj is not None]:
        M = np.array(ob.matrix_world)
        for c in ob.bound_box:
            pts.append((M @ np.r_[np.asarray(c, float), 1.0])[:3])
    return np.array(pts)


def _check_lifting_gear(scene):
    from ...core import gear_layout as GL
    from ...core import gear_points as GP
    from .. import gear_nodes, gear_window
    ld = _lift_loads(scene).get(GEAR_LOAD)
    _check(ld is not None, "the IBC is not a load")
    g = gear_nodes.graph(ld)
    kinds = [n["kind"] for n in g.nodes]
    _check(len(g.nodes) == 10 and kinds.count("swivel") == 1 and kinds.count("lift_point") == 2,
           f"the set has {len(g.nodes)} nodes ({', '.join(kinds)}): 10 with one swivel and two lift points expected")
    hoist = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    sw = next(n["id"] for n in g.nodes if n["kind"] == "swivel")
    _check(GL.kids(g, hoist) == [sw] and GL.kids(g, sw), "the swivel is not in between the hoist and the master link")
    have = gear_window.taken(ld)
    _check(sorted(have) == sorted(GP.numbered(g)), f"{len(have)} of 2 lifting points picked")
    st = gear_window.state_of(ld)
    put = gear_window._put(ld)
    bad = [w for w, s in gear_window.put_words(ld) if s == "bad"]
    _check(st in ("ok", "warn") and not bad, f"Put on the load: {bad or st or 'not put on'}")
    drawn = [r.obj for r in ld.rig_objects if r.obj is not None]
    _check(len(drawn) >= 5, f"{len(drawn)} pieces of gear drawn on the IBC (2 shackles, 2 legs, the master link)")
    _check(abs(put.get("tilt", 99.0)) < 3.0, f"the IBC tilts {put.get('tilt')}° on the set")
    return f"{len(g.nodes)} nodes, 2 points, tilt {put.get('tilt', 0):.1f}°, rating {put.get('rating')} t, {len(drawn)} " \
           f"pieces drawn, {st}"


def _cog_in_view(scene, with_hook: bool = False, load=None) -> str:
    """Task 0231: what the camera must show at a Lifting stop – the load's CoG is in the picture and nothing but the
    load itself is between the camera and the CoG (a ray from the camera to the CoG; study 0224 found the crane's own
    carrier deck in the way at every Lifting stop, which no check had caught); with ``with_hook`` the hook block is in
    the picture too. ValueError with the plain reason."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from .. import lifting
    L = lifting.plan(scene)
    if not L.loads:
        raise ValueError("no load in the lifting plan")
    ld = load or L.loads[0]
    cam = scene.camera
    if cam is None:
        raise ValueError("the stop has no camera")
    cog = lifting.cog_world(ld)
    if cog is None:
        raise ValueError("the load has no CoG marker")
    cog = Vector(tuple(cog))
    mine = {o.name for o in lifting.load_parts(ld)}
    eye = cam.matrix_world.translation.copy()
    ray = cog - eye
    dist = ray.length
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, _n, _i, ob, _m = scene.ray_cast(dg, eye, ray.normalized(), distance=dist + 0.01)
    drawn = ob is not None and (ob.get("fr_rigging") or ob.get("fr_reeved"))     # the app's slings and rope (0232)
    if ok and ob is not None and ob.name not in mine and not drawn and (loc - eye).length < dist - 0.02:
        raise ValueError(f"'{ob.get(build_mod().PROP_NAME, ob.name)}' is between the camera and the CoG "
                         f"({(loc - eye).length:.1f} of {dist:.1f} m from the camera)")
    uv = world_to_camera_view(scene, cam, cog)
    if not (0.02 < uv.x < 0.98 and 0.02 < uv.y < 0.98 and uv.z > 0):
        raise ValueError(f"the CoG is not in the picture (at {uv.x:.2f}, {uv.y:.2f})")
    out = f"the CoG is in view, nothing between it and the camera ({dist:.1f} m)"
    if with_hook:
        c = L.cranes[0] if L.cranes else None
        hook = lifting._hook_block_world(scene, c) if c is not None else None
        if hook is None:
            raise ValueError("the crane has no hook block")
        uh = world_to_camera_view(scene, cam, Vector(tuple(hook)))
        if not (0.0 < uh.x < 1.0 and 0.0 < uh.y < 1.0 and uh.z > 0):
            raise ValueError(f"the hook block is not in the picture (at {uh.x:.2f}, {uh.y:.2f})")
        out += ", the hook block too"
    return out


def build_mod():
    from .. import build
    return build


def _check_lifting_place(scene):
    from .. import lifting
    return lifting.check_rig(scene) + "; " + _cog_in_view(scene)


def _check_lifting_cog(scene):
    from .. import lifting
    return lifting.check_cog(scene) + "; " + _cog_in_view(scene)


def _check_lifting_hook(scene):
    from .. import lifting
    return lifting.check_example(scene) + "; " + _cog_in_view(scene, with_hook=True)


def _check_lifting_rig(scene):
    from .. import lifting, lifting_rig, lifting_rope
    L = lifting.plan(scene)
    ld = _lift_loads(scene)["Pump skid"]
    r = lifting_rig.result(ld)
    _check(len(ld.points) == 4 and r is not None and r["tilt"] > 1.0, "the skid does not hang tilted on 4 legs")
    near = max(r["legs"], key=lambda lg: lg["force"])
    msg = lifting_rig.check_hang(scene, L.cranes[0], ld)
    words = lifting_rig.hook_words(r)                        # task 0813
    _check(r.get("how") == "quad" and words, f"the chains do not hang in a link in the hook ({r.get('how')})")
    return (msg + f"; {words}; most: leg {near['name']}; " + lifting_rope.check(scene, L.cranes[0]) + "; "
            + _cog_in_view(scene, with_hook=True, load=ld))


def _check_lifting_path(scene):
    from .. import callouts, lifting, lifting_path
    ld = _lift_loads(scene)["Pump skid"]
    seen = _cog_in_view(scene, with_hook=True, load=ld)      # first: a part put in the way also dates the checks
    r = lifting_path.result(scene)
    _check(r is not None and not lifting_path.stale(scene), "the lift path was not checked")
    ids = [x["id"] for x in r["rows"]]
    _check(ids[:4] == ["C1", "C10", "SETUP", "C5"] and "C3" in ids and "C4" in ids,
           f"the checks along the path are {ids}")
    worst = max(lifting_path.rows(scene), key=lambda x: x.key)
    lifting_path.go_to(scene, worst.id)
    there = scene.frame_current + scene.frame_subframe
    scene.frame_set(scene.frame_start)
    _check(abs(there - worst.t) < 0.02, f"Go there went to frame {there:.1f}, not the worst moment ({worst.t:.1f})")
    lab = lifting_path.data_box_label(scene)
    _check(lab is not None, "no lift data box")
    rows = callouts.label_text(scene, lab).split("\n")
    _check(len(rows) == 5 and "–" not in rows[3], f"the lift data box reads {rows}")
    return (f"{len(ids)} checks, worst {worst.title} {worst.status} at frame {worst.t:.0f}, {r['evaluations']} "
            f"moments; " + rows[3] + "; " + seen)


def _check_lifting_zones(scene):
    import os
    import tempfile

    from ...core import lifting as core
    from ...core import lifting_zones as Z
    from .. import lifting_path, lifting_zones
    seen = _cog_in_view(scene, with_hook=True, load=_lift_loads(scene)["Pump skid"])
    r = lifting_path.result(scene)
    _check(r is not None and not lifting_path.stale(scene), "the lift path was not checked")
    clr = next((x for x in r["rows"] if x["id"] == "CLR"), None)
    _check(clr is not None and clr["status"] != "not_checked", "no clearance row along the path")
    v = r.get("view") or {}
    zone = v.get("zone") or []
    _check(len(zone) >= 3 and all(Z.inside(zone, p[:2]) for p in v.get("path_world", [])),
           "the exclusion zone does not hold the load's path")
    _check(len(v.get("patches", [])) == 4, "the four outrigger mats are not coloured")
    _check(bool(v.get("rings")), "no reach ring")
    _check(lifting_zones.ground_on(scene), "the header's ground-drawing button is off")
    path = lifting_zones.plan_sheet(scene, os.path.join(tempfile.mkdtemp(prefix="fr_tour_sheet_"), "plan.html"))
    _check(os.path.getsize(path) > 2000, "the plan sheet is empty")
    worst = max(v["patches"], key=lambda d: d["force"])
    return (f"clearance {clr['value']} ({clr['status']}), zone {Z.polygon_area(zone):.0f} m², reach "
            f"{v['reach']['full']:g} m, heaviest mat {worst['name']} {core.force_t(worst['force']):.1f} t; " + seen)


def _check_lifting_plan(scene):
    import os
    import tempfile

    from ...core import dxf
    from .. import lifting_path, lifting_plan
    seen = _cog_in_view(scene, with_hook=True, load=_lift_loads(scene)["Pump skid"])
    _check(lifting_path.result(scene) is not None and not lifting_path.stale(scene), "the lift path was not checked")
    out = tempfile.mkdtemp(prefix="fr_tour_plan_")
    got = lifting_plan.write_pdf(scene, os.path.join(out, "plan.pdf"))
    _check(got["steps"] >= 4 and 1 <= got["pages"] - got["steps"] <= 2,      # task 0691: page 1 may go on to a 2nd
           f"{got['pages']} pages for {got['steps']} steps (the pick, hoist, slew, luff, lower expected)")
    dx = lifting_plan.write_dxf(scene, os.path.join(out, "drawings"))
    _check(len(dx["files"]) == 2 * dx["steps"], f"{len(dx['files'])} DXF files for {dx['steps']} steps")
    ents = dxf.read(open(dx["files"][0], encoding="ascii").read())
    layers = {e.get("layer") for e in ents}
    _check({"CRANE", "LOAD", "PADS", "ZONE", "DIMENSIONS"} <= layers, f"the plan view's DXF has the layers {layers}")
    live = lifting_plan.live_outlines(scene)
    _check(live is not None and len(live["crane"]) >= 5 and live["load"], "no outlines from above")
    return f"{got['pages']} pages, {len(dx['files'])} DXF files, {len(live['crane'])} crane outlines; " + seen


def _check_lifting_spreader(scene):
    from .. import lifting, lifting_rig
    L = lifting.plan(scene)
    ld = _lift_loads(scene)["Container"]
    r = lifting_rig.result(ld)
    _check(r is not None and len(r["legs"]) == 6, "the container does not hang on the frame (2 top + 4 legs)")
    _check(all(c["status"] != "red" for c in r["checks"]), "a rigging check is red")
    return lifting_rig.check_hang(scene, L.cranes[0], ld) + "; " + _cog_in_view(scene, load=ld)


stop("lifting_place", MOTION, "lifting", "Lifting: a crane placed",
     "On a quayside yard – an IBC on its pallet, a pump skid and a 20 ft container – stands the built-in AT-40 sample "
     "crane, placed from 8 Lifting plan > Equipment and set up on its four outriggers, each on a timber crane mat "
     "(pose 'Set up': beams out, pads down). Its joints carry its name ('AT-40 · Slew', 'AT-40 · Luff' …); the panel "
     "shows the planning-aid line and the SAMPLE line. Press Move… (Equipment): beside the mouse stand the radius to the "
     "load, the chart's capacity there and the crane use; Esc puts the crane back.", where="8 Lifting plan > Equipment", since="0.2.156", check=_check_lifting_place,
     setup=_lift_rest, models=ALL, order=760)

stop("lifting_cog", MOTION, "lifting", "Lifting: the load and its CoG",
     "The pump skid is the load (8 Lifting plan > Load: 6 t, an invented estimate). The CoG symbol – a circle in "
     "black and white quarters, 'CoG' next to it – sits inside the skid, off the middle of its frame because the pump "
     "and the motor stand on one side, drawn on top of everything; the panel says '(computed)'.", where="8 Lifting plan > Load", since="0.2.156", check=_check_lifting_cog,
     setup=_lift_rest, models=ALL, order=770)

stop("lifting_hook", MOTION, "lifting", "Lifting: Hook to here, crane use",
     "Above the skid: the AT-40 slewed, luffed and telescoped so its hook block hangs plumb 2 m above the skid's "
     "top, over the CoG. Hook & capacity shows the radius, the hook height, the boom, the chart row (next longer "
     "radius), the gross load (6 t + the rigging picked for it + the 0.45 t hook block), the crane use in % with "
     "'Within entered limits' and the hoist line pull on its 10 falls. Boom length above the buttons says 'Shortest "
     "that reaches'; its list offers the chart's boom lengths to keep for the plan.",
     where="8 Lifting plan > Hook & capacity", since="0.2.156", changed="0.2.663", check=_check_lifting_hook,
     setup=_lift_rest, models=ALL, order=780)

stop("lifting_rig", MOTION, "lifting", "Lifting: skid on a 4-leg sling",
     "The pump skid hangs on the AT-40's hook on a 4-leg grade 8 chain set (4 m legs, a 4.75 t bow shackle in each "
     "padeye – found by their names). Its CoG is off the middle (pump and motor on one side), so it hangs tilted a "
     "few degrees with the CoG straight under the hook; 8 Lifting plan > Rigging lists each leg's angle and force – "
     "the legs nearest the CoG carry most – and the checks: sling legs (two legs carry, C3) and each shackle (C4). "
     "The hoist rope runs in its 10 falls over 5 head and 5 block sheaves to the winch drum. Go close to the hook: a "
     "master link hangs in it, round its steel, with two links that take two chains each; each chain ends in the bow of "
     "its shackle.",
     where="8 Lifting plan > Rigging", since="0.2.192", changed="0.2.663", check=_check_lifting_rig, setup=_lift_rig,
     models=ALL, order=790)

stop("lifting_spreader", MOTION, "lifting", "Lifting: container on a frame",
     "The empty 20 ft container (2.3 t) hangs under the LF-20 lifting frame: two top legs from the hook to the "
     "frame, four short legs straight down to its top corner castings (found by name). Rigging shows the six legs "
     "– the four bottom ones nearly vertical – and the checks: the top legs (C2), the frame's WLL and each bottom leg "
     "and shackle (C4); none red.",
     where="8 Lifting plan > Rigging", since="0.2.192", check=_check_lifting_spreader, setup=_lift_spreader,
     models=ALL, order=800)

stop("lifting_gear", MOTION, "lifting", "Lifting: the Lifting gear window",
     "The IBC on its pallet (1.1 t, an estimate) is a second load. In 8 Lifting plan > Rigging > Lifting gear… the card "
     "'Hoist + 2 legs' started its set; a click on the hoist and on Swivel in the gear strip snapped a swivel in between "
     "the hoist and the master link; two opposite lifting eyes on top of the IBC were clicked in the window's 3D view "
     "(blue markers 1 and 2) and Put on the load drew the gear on it: a 3.25 t bow shackle in each eye, two chain legs "
     "up to the master link. The IBC hangs level (tilt under 1°); the words under the canvas: nothing red – amber only "
     "for the 10 mm eye plates in the shackles' wider jaws (spacers keep a shackle in line).",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.419", check=_check_lifting_gear, setup=_lift_gear,
     models=ALL, order=810)

stop("lifting_heave", MOTION, "lifting", "Lifting: passive heave unit",
     "A 5 t box hangs on a set with a passive heave unit (the sample 10 t size, a gas spring with a rod) between the "
     "crane's hook and the four chains: a cylinder with its rod and two gas bottles, drawn as far out as the load "
     "pulls it. 8 Lifting plan > Rigging lists the unit's mass with the gear and its row 'Heave unit: not checked' – "
     "on land it is only a heavy link; how much it softens a ship's motion is not said here.",
     where="8 Lifting plan > Rigging", since="0.2.675", check=_check_lifting_heave, setup=_lift_heave,
     models=ALL, order=812)

stop("lifting_own_gear", MOTION, "lifting", "Lifting: Make lifting gear",
     "An invented H-frame spreader was made from its STEP file with 8 Lifting plan > Equipment > Make lifting gear…: "
     "the app proposed its top padeye and its four hooks (1 top · 4 bottom), its WLL 12 t was typed and Use once kept it "
     "in the project. Equipment lists it under 'Own lifting gear in this project' (nothing new in the 3D view: it is "
     "kept as data and a mesh). Press its Edit… to open the window: the page on the left (steps 1–5, one open; Keep it "
     "at the bottom), the H-frame alone on the right with green top and blue bottom markers; hover a hole to light it.",
     where="8 Lifting plan > Equipment > Make lifting gear…", since="0.2.466", check=_check_own_gear, setup=_own_gear,
     models=ALL, order=815)

stop("lifting_path", MOTION, "lifting", "Lifting: lift path and checks",
     "The pump skid is lifted onto a spot on the quay beside it: 8 Lifting plan > Lift path & checks proposed the "
     "steps (take the load, hoist 2 m clear, slew, luff / telescope, lower, set down) as an animation 'Lift Pump skid' and checked it along the "
     "whole path. The table lists every check with its worst use, colour and frame – crane use, line pull, set-up "
     "(beams out, jacks down), outriggers on their 1.44 m mats against 200 kPa, sling legs and shackles; backward "
     "stability grey (the chart's counterweight). The magnifier of a row (Go there) puts the timeline on its worst "
     "moment; the lift data box beside the hook block shows the load, the radius, the crane use and the worst status so far; a use bar "
     "sits beside the hook in the 3D view. Press Set-down point…: the radius, capacity and use of the point under the "
     "mouse stand beside it and the crane's reach is a circle on the ground; Esc leaves the path as it is.",
     where="8 Lifting plan > Lift path & checks", since="0.2.269", changed="0.2.709", check=_check_lifting_path, setup=_lift_path,
     models=ALL, order=820)

stop("lifting_ground", MOTION, "lifting", "Lifting: from the ground",
     "The pump skid stands on the quay, its chains slack. The hook goes up, the chains go tight, the skid comes off the "
     "ground, travels and is set down: at the end it stands and the chains are slack again. One chain was 30 cm short, "
     "so the skid hung off level: Hang it level (8 Lifting plan > Rigging, also in Lift path & checks) worked out the four "
     "leg lengths and hung it again. Film length in Lift path & checks makes the whole film 60 s; type 20 and the line "
     "under it says the shortest the crane can do.",
     where="8 Lifting plan > Lift path & checks", since="0.2.709", check=_check_lifting_ground, setup=_lift_ground,
     models=ALL, order=825)

stop("lifting_zones", MOTION, "lifting", "Lifting: clearance and zones",
     "The same lift seen from above, the 3D view header's grid button pressed (it turns the drawing on the ground on "
     "and off; off in a new project). On the ground: a red dashed outline – the exclusion zone round the crane's tail "
     "swing, its outriggers and the skid's path, 1 m wider; two rings round the slew axis – red where the chart still "
     "carries the skid, amber within your 75 % limit; the four mats coloured by the pressure under them. 8 Lifting plan "
     "> Clearance & zones shows three distances needed – Power lines, Machines, Structures (3.05 m "
     "each, the OSHA voltage table under them), the Mark as buttons and how many obstacles of each kind the lift has "
     "– and the clearance now; the table of Lift path & checks has its row 'Clearance' naming the kind – red here: the counterweight swings past the rail of the ship at the quay. The camera "
     "view (Numpad 0) shows the same marks. Plan sheet… opens the plan view, the range diagram and the checks to "
     "print.",
     where="8 Lifting plan > Clearance & zones", since="0.2.275", changed="0.2.508", check=_check_lifting_zones, setup=_lift_zones,
     models=ALL, order=830)

stop("lifting_plan", MOTION, "lifting", "Lifting: plan and drawings",
     "The same lift from above, now with the outlines of the crane (carrier, outriggers, superstructure, "
     "counterweight, boom, hook block) and of the skid on the ground, as the printed plan draws them. 8 Lifting plan > "
     "Plan and drawings: Plan sheet (PDF)… opens the lift plan – page 1 with every check and the steps, then a page "
     "per step (the pick, hoist clear, slew, luff / telescope, lower) with a plan and a side view to scale, the "
     "radius, the hook and tip height, the tail swing, the outrigger spread and the pads measured, a title block "
     "naming who approved it; the fold Sign-off on the sheet takes Prepared by, Checked by and Approved by with their "
     "dates (page 1 prints three boxes); Drawings (DXF)… writes the same views as DXF files in mm for CAD.",
     where="8 Lifting plan > Plan and drawings", since="0.2.309", changed="0.2.369", check=_check_lifting_plan, setup=_lift_plan,
     models=ALL, order=840)
