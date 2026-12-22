"""Test tour set "lifting_wrap": slings round a part – its build and its stop (task 0604f).

The invented pipe of ``test_wrap.step`` (``tools/make_test_wrap.py``: a pipe Ø610 × 6 m on two saddles, a box beam
beside it) on two round slings in a choke, made as a person makes it in the Lifting gear window: the card '2 slings
round a part', each sling's spot clicked on the pipe, Put on the load, then hung on the hook of the built-in AT-40.
``set_up_example`` is shared by the stop and the PC check's line ``lifting.wrap`` (the same steps; no window needed).

Task 0657d: sling A is picked from an invented company's table (``EXAMPLE_TABLE``: its 3.2 t blue row), sling B stays
on the EN 1492 colour code; the stop "Lifting: own sling colours" shows the two side by side.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and each stop
at their place in the tour."""

from __future__ import annotations

import os

from ..tour import (  # noqa: F401
    ALL, Build, DATA, LIFT_VIEW, MOTION, _camera, _check, _shot, _update, _yard, _yard_crane, stop, tour_set)

WRAP_LOAD, WRAP_PART, WRAP_MASS = "Pipe", "PIPE", 1.15     # t: the invented pipe (an estimate)
WRAP_SPOTS = (-0.8, 0.8)        # m along the pipe (world x) where the two slings are clicked, from above
WRAP_SLING = 5.0                # m: each round sling (the card's 3 m are too short for spots 3 m apart)
WRAP_CRANE, WRAP_CRANE_AT = "AT-40", (-5.0, 7.6)          # the crane behind the pipe, its slew axis 7.6 m off it
COMPANY_WLL, COMPANY_COLOUR, COMPANY_WIDTH = 3.2, "#1E88E5", 62.0       # the row sling A takes (task 0657d)
EXAMPLE_TABLE = {                          # an invented company's sling table (task 0657d): the tour and the PC check
    "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
    "name": "Example Lifting Ltd slings", "id": "example-lifting-ltd", "version": 1,
    "units": {"mass": "t", "length": "m"}, "source": "invented example",
    "slings": {"round_sling": {"rows": [
        {"wll": 1, "colour": "violet", "width": 40, "thickness": 6},
        {"wll": 2, "colour": "green", "width": 55, "thickness": 8, "default": True},
        {"wll": COMPANY_WLL, "colour": COMPANY_COLOUR, "width": COMPANY_WIDTH, "thickness": 9},
        {"wll": 5, "colour": "red", "width": 80, "thickness": 11}], "lengths": [1, 2, 3, 4, 5, 6]}},
}


def example_table():
    """``EXAMPLE_TABLE`` as a table (nothing is read from or written to the user's folders)."""
    from ...core import sling_standard as SS
    return SS.read(EXAMPLE_TABLE, "company")


def wrap_part(scene):
    from .. import build, logic
    for r in build.model_roots(scene):
        for o in [r] + list(logic.descendants(r)):
            if o.get(build.PROP_NAME) == WRAP_PART:
                return o
    raise ValueError(f"No part '{WRAP_PART}' in the project: open test_wrap.step")


def set_up_example(scene, crane=None, hang: bool = True, table=None):
    """The pipe as a load on the card '2 slings round a part', its two spots clicked from above (a ray each, as the
    window's click), Put on the load, then – ``hang`` and a ``crane`` – the hook put above it and the pipe hung on the
    hook. ``table`` (a ``sling_standard.Standard``): sling A takes its 3.2 t row first, sling B EN 1492's 2 t (task 0657d).
    Returns (load, Put on's ``WrapPut``); ValueError with the plain reason."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import gear_nodes as GN
    from .. import gear_window as GW
    from .. import lifting, lifting_rig
    pipe = wrap_part(scene)
    ld = lifting.new_load(scene, [pipe], WRAP_LOAD)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", WRAP_MASS, "ESTIMATE"
    GW.set_load(ld)
    if bpy.ops.fresing.gear_card(card="2 round part") != {"FINISHED"}:
        raise ValueError("The card '2 slings round a part' did not start the set")
    ld = GW.the_load(scene)
    g = GW.graph(ld)
    for n in g.nodes:                          # 5 m slings (the card's 3 m lean > 20° along the pipe: amber)
        if n["kind"] == "round_sling":
            n["length"] = WRAP_SLING
    GN.set_graph(ld, g, "numbers")
    if table is not None:
        from .. import sling_tables as ST
        from ...core import sling_standard as SS
        g = GW.graph(ld)
        a, b = [n for n in g.nodes if n["kind"] == "round_sling"]
        # B pinned to EN 1492: on a PC with its own company table the card would have given it that table's look
        for n, wll, std in ((a, COMPANY_WLL, table), (b, 2.0, SS.the_builtin())):
            new = ST.stamped(n, "round_sling", wll, WRAP_SLING, std)
            n.clear()
            n.update(new)
        g.touch()
        GN.set_graph(ld, g, "sling")
    GN.select_node(None)
    _update()
    bb = np.array([pipe.matrix_world @ Vector(c) for c in pipe.bound_box])
    for k, x in enumerate(WRAP_SPOTS):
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
            raise ValueError("The AT-40 does not reach above the pipe")
        a = lifting.hook_to(scene, crane, p, ld)
        if not a.ok:
            raise ValueError(f"Hook to here: {a.reason}")
        lifting_rig.hang(scene, crane, ld)
        _update()
    return ld, put


def summary(scene) -> dict:
    """What the stop and the PC check judge: the slings drawn, their choke angles, tilt, the C4 row, the Rigging rows."""
    from .. import gear_window as GW
    from .. import lifting_rig, lifting_wrap
    ld = next((x for x in scene.fresing.lifting.loads if x.name == WRAP_LOAD), None)
    if ld is None:
        raise ValueError("the pipe is not a load")
    r = lifting_rig.result(ld) or {}
    wraps = r.get("wraps", [])
    c4 = [c for c in r.get("checks", []) if c.get("check") == "C4"]
    return {"load": ld, "state": ld.rig_state, "wraps": wraps, "c4": c4, "tilt": float(r.get("tilt", 99.0)),
            "drawn": lifting_wrap.drawn(ld), "rows": lifting_rig.wrap_rows(scene, ld), "put": GW._put(ld)}


@tour_set("lifting_wrap", "Lifting plan, slings round a part", "test_wrap.step", added="0.2.500",
          changed="0.2.627", order=605)
def build_lifting_wrap(b: Build):
    """Task 0604f: the pipe on a quayside yard, two round slings choked round it 0.8 m each side of its middle,
    hung on the hook of the AT-40 behind it; the camera looks from the beam's side, close on the pipe and the hook."""
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", WRAP_CRANE), WRAP_CRANE_AT)
    try:
        set_up_example(sc, c, table=example_table())
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, "Tour lifting wrap", lens=35.0, points=_wrap_points(sc))
    _shot(b, "@lifting_wrap")
    _shot(b, "@lifting_sling_table")        # the same picture: the next stop looks at the colours


def _wrap_points(scene):
    """The pipe, its slings and the hook block: what the picture frames."""
    import numpy as np

    from .. import lifting
    s = summary(scene)
    obs = list(lifting.load_parts(s["load"])) + s["drawn"]
    pts = []
    for ob in obs:
        M = np.array(ob.matrix_world)
        for c in ob.bound_box:
            pts.append((M @ np.r_[np.asarray(c, float), 1.0])[:3])
    L = lifting.plan(scene)
    if L.cranes:                               # the hook block the slings hang from
        h = np.asarray(lifting._hook_block_world(scene, L.cranes[0]), float)
        pts += [h + (0.0, 0.0, 0.6), h - (0.0, 0.0, 0.3)]
    return np.array(pts)


def _check_lifting_wrap(scene):
    s = summary(scene)
    _check(s["state"] == "HUNG", f"the pipe is not on the hook ({s['state']})")
    _check(len(s["wraps"]) == 2, f"{len(s['wraps'])} slings round the pipe in Rigging: 2 expected")
    _check(len(s["drawn"]) == 2, f"{len(s['drawn'])} slings drawn round the pipe: 2 expected")
    for w in s["wraps"]:
        _check(w.get("hitch") == "choke", f"sling {w.get('name')} is a {w.get('hitch')}, not a choke")
        ang = float(w.get("angle") or 0.0)
        _check(100.0 <= ang <= 180.0, f"sling {w.get('name')}'s choke angle is {ang:.0f}°")
    _check(abs(s["tilt"]) < 3.0, f"the pipe tilts {s['tilt']:.1f}° on the hook")
    _check(bool(s["c4"]) and all(c["status"] != "red" for c in s["c4"]), "the slings' C4 row is red or missing")
    _check(len(s["rows"]) == 2 and all("round PIPE – choke" in w for w in s["rows"]),
           f"Rigging's rows: {s['rows']}")
    return "; ".join(s["rows"]) + f"; tilt {s['tilt']:.1f}°, C4 {s['c4'][0]['status']}"


stop("lifting_wrap", MOTION, "lifting_wrap", "Lifting: slings round a part",
     "A pipe (Ø610 mm, 6 m, 1.15 t – invented) lies on two saddles; beside it a box beam. In 8 Lifting plan > Rigging "
     "> Lifting gear… the card '2 slings round a part' started its set (a crane hook, a master link, two green 2 t round "
     "slings, sling A then picked from a company's own table as a blue 3.2 t one (the next stop), 5 m long for this example (the card's own are 3 m), each ending in a node 'Round a part'); each sling's spot was clicked on the "
     "pipe, 0.8 m either side of its middle (the section under the mouse lights up as a ring), and Put on the load drew both slings choked round "
     "the pipe. Hang on the hook hung it on the AT-40: the two slings run from the hook down to the pipe and once "
     "round it, the choke's eye pulled tight on top. Rigging lists a row per sling ('Sling B round PIPE – choke 121°, "
     "1.60 t': the 2 t sling rated × 0.8 in a choke; sling A's row says 2.56 t) and the C4 row 'Slings round a part', green; the pipe hangs "
     "level.",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.500", changed="0.2.627", check=_check_lifting_wrap,
     setup=None, models=ALL, order=812)


def company_slings(scene) -> list:
    """(sling's name, its drawn colour, width in mm, WLL in t) of the two slings in the set, A first."""
    from .. import gear_window as GW
    from ...core import sling_standard as SS
    ld = summary(scene)["load"]
    slings = [n for n in GW.graph(ld).nodes if n["kind"] == "round_sling"]
    out = []
    for k, n in enumerate(slings):
        lk = SS.look("round_sling", n)
        out.append((chr(ord("A") + k), lk["colour"], float(lk["width"]), float(n.get("wll", 0))))
    return out


def _check_sling_table(scene):
    got = company_slings(scene)
    _check(len(got) == 2, f"{len(got)} round slings in the set: 2 expected")
    a, b = got
    _check(a[1:] == (COMPANY_COLOUR, COMPANY_WIDTH, COMPANY_WLL),
           f"sling A is {a[1]}, {a[2]:g} mm, {a[3]:g} t – not the company's {COMPANY_WLL:g} t row")
    _check(b[1] == "green" and b[3] == 2.0, f"sling B is {b[1]}, {b[3]:g} t – not the EN 1492 green 2 t")
    s = summary(scene)
    _check(len(s["drawn"]) == 2, f"{len(s['drawn'])} slings drawn round the pipe: 2 expected")
    return f"sling A {a[3]:g} t {a[1]} {a[2]:g} mm (the company's), sling B {b[3]:g} t {b[1]} {b[2]:g} mm"


stop("lifting_sling_table", MOTION, "lifting_wrap", "Lifting: own sling colours",
     "The same pipe on its two slings. Sling A was picked from an invented company's table, 'Example Lifting Ltd slings': "
     "3.2 t, blue (#1E88E5), 62 mm wide; sling B is the EN 1492 colour code's green 2 t. Both are drawn in their own "
     "colour and width on the pipe and in the Lifting gear window (8 Lifting plan > Rigging > Lifting gear…): select a "
     "sling there and its Size and Length rows list the sizes of the table in use, with 'From: <table> v1' under them. "
     "A company makes its own table in Fresing Settings > General > Sling colours and sizes > Edit…, saved in its "
     "Lifting equipment folder; a project keeps the colour and size it was given, also on a computer without that folder.",
     where="Fresing Settings > General > Sling colours and sizes", since="0.2.627", check=_check_sling_table,
     setup=None, models=ALL, order=812.5)
