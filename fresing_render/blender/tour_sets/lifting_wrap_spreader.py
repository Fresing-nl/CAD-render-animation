"""Test tour set "lifting_wrap_spreader": slings round a part, hung from a spreader (task 0655d), and the same lift on the web 3D page (task 0735).

The box beam of ``test_wrap.step`` (``tools/make_test_wrap.py``) on the card 'Beam + 2 slings round a part' – the
built-in spreader beam SB-10, two web slings 1 t x 2 m choked round the beam with pads – each sling's spot clicked on
the beam from above (a ray each, as the window's click), Put on the load, then hung on the hook of the built-in AT-40.
``set_up_example`` is shared by the stop and the PC check's line ``lifting.wrap_spreader`` (the same steps, no window
needed). The model is the one of the set "lifting_wrap" (no new model); a set of its own because a stop's camera belongs
to its set's build."""

from __future__ import annotations

import os

from ..tour import (
    ALL, DATA, LIFT_VIEW, MOTION, Build, _camera, _check, _shot, _update, _yard, _yard_crane, stop, tour_set)
from .lifting_wrap import WRAP_CRANE, WRAP_CRANE_AT

SP_LOAD, SP_PART, SP_MASS = "Beam", "BOX BEAM", 0.85      # t: the invented box beam (an estimate)
SP_SPOTS = (-2.0, 2.0)                                     # m along the beam (world x): the two slings' spots
SLIDER = "Swing the beam"                                  # task 0735: the lead motion the 3D page is checked with
PAGE_PCT = (0.0, 25.0, 50.0, 75.0, 100.0)


def spreader_part(scene):
    from .. import build, logic
    for r in build.model_roots(scene):
        for o in [r] + list(logic.descendants(r)):
            if o.get(build.PROP_NAME) == SP_PART:
                return o
    raise ValueError(f"No part '{SP_PART}' in the project: open test_wrap.step")


def set_up_example(scene, crane=None, hang: bool = True):
    """The box beam as a load on the card 'Beam + 2 slings round a part', its two spots clicked from above, Put on the
    load, then – ``hang`` and a ``crane`` – the hook put above it and the beam hung on the hook. Returns (load, Put on's
    ``WrapPut``); ValueError with the plain reason."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import gear_nodes as GN
    from .. import gear_window as GW
    from .. import lifting, lifting_rig
    from ...core import lifting_set as LS
    beam = spreader_part(scene)
    ld = lifting.new_load(scene, [beam], SP_LOAD)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", SP_MASS, "ESTIMATE"
    GW.set_load(ld)
    if bpy.ops.fresing.gear_card(card=LS.BEAM_ROUND) != {"FINISHED"}:
        raise ValueError("The card 'Beam + 2 slings round a part' did not start the set")
    GN.select_node(None)
    _update()
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    for k, x in enumerate(SP_SPOTS):
        o = (float(x), float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0)
        got, why = GW.pick_ray(bpy.context, o, (0.0, 0.0, -1.0))
        if why or got != chr(ord("A") + k):
            raise ValueError(f"Sling {chr(ord('A') + k)}'s spot: {why or got}")
    put = GW.put_on(bpy.context, GW.the_load(scene))
    if put.blocked:
        raise ValueError("Put on the load: " + "; ".join(w for w, s in put.words if s == "bad"))
    ld = GW.the_load(scene)
    if hang and crane is not None:
        p = lifting.above_load(scene, ld, rigging=True, crane=crane)
        if p is None:
            raise ValueError("The AT-40 does not reach above the beam")
        a = lifting.hook_to(scene, crane, p, ld)
        if not a.ok:
            raise ValueError(f"Hook to here: {a.reason}")
        lifting_rig.hang(scene, crane, ld)
        _update()
    return ld, put


def summary(scene) -> dict:
    """What the stop and the PC check judge: the slings and the spreader drawn, the tilt, the C4 rows, Rigging's rows."""
    from .. import lifting_rig, lifting_wrap
    ld = next((x for x in scene.fresing.lifting.loads if x.name == SP_LOAD), None)
    if ld is None:
        raise ValueError("the beam is not a load")
    r = lifting_rig.result(ld) or {}
    c4 = [c for c in r.get("checks", []) if c.get("check") == "C4"]
    return {"load": ld, "state": ld.rig_state, "wraps": r.get("wraps", []), "c4": c4,
            "tilt": float(r.get("tilt", 99.0)), "drawn": lifting_wrap.drawn(ld),
            "spreader": _spreader_pieces(ld), "rows": lifting_rig.wrap_rows(scene, ld)}


def _spreader_pieces(ld) -> list:
    """What Hang on the hook drew above the slings: the spreader, the master link and the top legs (Rigging's names:
    ``FR spreader <load>``, ``FR master link <load>``, ``FR sling <load> top N``)."""
    return [r.obj for r in ld.rig_objects if r.obj is not None
            and (r.obj.name.startswith(("FR spreader", "FR master link")) or " top " in r.obj.name)]


def add_slider(scene, crane) -> str:
    """Task 0735: the lead motion 'Swing the beam' – the crane's hoist 1 m up, then a slew of 30° – from where the hook
    stands."""
    import math

    from .. import joints, lead_motions, lifting
    from ...core import lead_motions as lm
    pre = lifting.prefix(crane)
    rows = []
    for name, by, a, b in (("Hoist", 1.0, 0.0, 50.0), ("Slew", math.radians(30.0), 30.0, 100.0)):
        j = joints.find(scene, pre + name)
        v = float(joints.get_value(j))
        lo, hi = joints.limits(j)
        up = hi is None or v + by <= hi
        rows.append(lm.Row(j.name, v, v + by if up else v - by, a, b))
    if lead_motions.find(scene, SLIDER) is None:
        lead_motions.add(scene, SLIDER, rows)
    return SLIDER


def page(scene, folder: str, size: int = 256) -> dict:
    """Task 0735: the web 3D model saved as Export… does, live light, and every piece of the lift – the slings round the
    beam, the spreader, its top legs, the link – compared with the app at five places of the slider. Returns the
    export's result, the pieces, the worst distance (m), their nodes and the slider's number; ValueError in words."""
    import bpy
    import numpy as np

    from .. import lead_motions, web3d
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_lead as lead
    s = summary(scene)
    pieces = list(s["drawn"]) + list(s["spreader"])
    m = lead_motions.find(scene, SLIDER)
    was = m.position
    m.position = 0.0
    bpy.context.view_layer.update()
    try:
        job = web3d.Job(scene, os.path.join(folder, "Beam under a spreader.glb"), size=size, animation=False,
                        light="LIVE")
        out = job.run()
        doc, binary = core.read_glb(open(out["path"], "rb").read())
        with open(out["html"], encoding="utf-8") as fh:
            block = env.page_settings(fh.read()).get("lead") or {}
        names = [x["name"] for x in block.get("motions", [])]
        if SLIDER not in names:
            raise ValueError(f"the slider '{SLIDER}' is not on the page ({names})")
        node = {ob: n for ob, n in job._nodes}
        gone = [ob.name for ob in pieces if ob not in node]
        if gone:
            raise ValueError(f"not on the page: {', '.join(gone)}")
        k, ids, worst = names.index(SLIDER), [node[ob] for ob in pieces], 0.0
        for p in PAGE_PCT:
            m.position = p
            bpy.context.view_layer.update()
            got = lead.page_places(doc, binary, block, ids, [(k, p)])
            for ob, M in zip(pieces, got):
                box = np.c_[np.array(ob.bound_box, float), np.ones(8)]
                off = float(np.linalg.norm((box @ (M - np.array(ob.matrix_world)).T)[:, :3], axis=1).max())
                worst = max(worst, off)
                if off > 1e-3:
                    raise ValueError(f"at {p:.0f} % the page's {ob.name} is {off * 1000:.1f} mm off the app's")
    finally:
        m.position = was
        bpy.context.view_layer.update()
    return {"out": out, "pieces": pieces, "worst": worst, "nodes": ids, "slider": k}


@tour_set("lifting_wrap_spreader", "Lifting plan, slings round a part from a spreader", "test_wrap.step",
          added="0.2.590", changed="0.2.663", order=606)
def build_lifting_wrap_spreader(b: Build):
    """Task 0655d: the box beam on a quayside yard under the SB-10, its two web slings choked round it 2 m either side
    of its middle, hung on the hook of the AT-40 behind it; the camera looks at the beam, the spreader and the hook."""
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", WRAP_CRANE), WRAP_CRANE_AT)
    try:
        set_up_example(sc, c)
        add_slider(sc, c)
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, "Tour lifting wrap spreader", lens=35.0, points=_points(sc))
    _shot(b, "@lifting_wrap_spreader")
    _shot(b, "@lifting_page")


def _points(scene):
    """The beam, its slings, the spreader and the hook block: what the picture frames."""
    import numpy as np

    from .. import lifting
    s = summary(scene)
    obs = list(lifting.load_parts(s["load"])) + s["drawn"] + s["spreader"]
    pts = []
    for ob in obs:
        M = np.array(ob.matrix_world)
        for c in ob.bound_box:
            pts.append((M @ np.r_[np.asarray(c, float), 1.0])[:3])
    L = lifting.plan(scene)
    if L.cranes:
        h = np.asarray(lifting._hook_block_world(scene, L.cranes[0]), float)
        pts += [h + (0.0, 0.0, 0.6), h - (0.0, 0.0, 0.3)]
    return np.array(pts)


def _check_lifting_wrap_spreader(scene):
    s = summary(scene)
    _check(s["state"] == "HUNG", f"the beam is not on the hook ({s['state']})")
    _check(len(s["wraps"]) == 2, f"{len(s['wraps'])} slings round the beam in Rigging: 2 expected")
    _check(len(s["drawn"]) == 2, f"{len(s['drawn'])} slings drawn round the beam: 2 expected")
    _check(len(s["spreader"]) >= 3, f"the spreader's pieces drawn: {len(s['spreader'])} (spreader, link, top legs)")
    _check(abs(s["tilt"]) < 1.0, f"the beam tilts {s['tilt']:.1f}° under the spreader")
    _check(bool(s["c4"]) and all(c["status"] != "red" for c in s["c4"]), "a C4 row is red or missing")
    _check(len(s["rows"]) == 2 and all("round BOX BEAM" in w for w in s["rows"]), f"Rigging's rows: {s['rows']}")
    return "; ".join(s["rows"]) + f"; {len(s['spreader'])} spreader pieces, tilt {s['tilt']:.1f}°, C4 {s['c4'][0]['status']}"


stop("lifting_wrap_spreader", MOTION, "lifting_wrap_spreader", "Lifting: slings from a spreader",
     "A box beam (0.85 t – invented) lies on the yard. In 8 Lifting plan > Rigging > Lifting gear… the card 'Beam + 2 "
     "slings round a part' started its set (a crane hook, a master link, the built-in spreader beam SB-10 and under it "
     "two web slings of 1 t, 2 m, each ending in a node 'Round a part' with pads); each sling's spot was clicked on the "
     "beam, 2 m either side of its middle, and Put on the load drew both slings choked round the beam, the spreader "
     "above it and its two top legs to the master link. Hang on the hook hung it on the AT-40: the spreader hangs level "
     "under the hook and each sling runs straight down from one of its padeyes to the beam. Rigging lists a row per "
     "sling ('Sling A round BOX BEAM – choke …') and the C4 row, green; the beam hangs level.",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.590", check=_check_lifting_wrap_spreader,
     setup=None, models=ALL, order=813)


def _check_lifting_page(scene):
    import tempfile
    try:
        got = page(scene, tempfile.mkdtemp(prefix="Fresing tour lifting page "))
    except ValueError as exc:
        _check(False, str(exc))
    return (f"{len(got['pieces'])} pieces of lifting gear on the page, at most {got['worst'] * 1000:.2f} mm off the app "
            f"at five places of the slider")


stop("lifting_page", MOTION, "lifting_wrap_spreader", "The lifting gear on the 3D page",
     "The box beam hangs on two slings under the SB-10. Make > Web 3D model… saves the page: everything between the hook "
     "and the beam is on it – the two web slings round the beam in their violet (1 t), the yellow spreader, its two top "
     "legs and the link. In the page's Motions the slider 'Swing the beam' lifts the beam 1 m and swings it 30° aside: "
     "slings and spreader go along as in the app (top bar > Lead motions > Swing the beam).",
     where="5 Scene & Render > Web 3D model", since="0.2.625", check=_check_lifting_page, setup=None, models=ALL, order=813.2)
