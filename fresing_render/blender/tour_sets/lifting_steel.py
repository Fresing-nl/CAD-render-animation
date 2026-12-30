"""Test tour set "lifting_steel": a company's own chains and wire ropes (task 0657e).

The invented loads of ``test_loads.step`` on the quayside: the pump skid on the card '4 legs', its four chains picked
from an invented company's table (13 mm grade 10, a blue tag), its four padeyes clicked, hung on the hook of the built-in
AT-40; the IBC beside it on two 10 mm wire ropes of the same table, put on the load and left
standing (a tag is drawn on a set that hangs in a hook).
``set_up_example`` is shared by the stop and the PC check's line ``lifting.steel_table`` (no window needed)."""

from __future__ import annotations

import os

from ..tour import (
    ALL, DATA, LIFT_VIEW, MOTION, Build, _camera, _check, _shot, _update, _yard, _yard_crane, stop, tour_set)

STEEL_CRANE, STEEL_CRANE_AT = "AT-40", (1.0, 7.6)
SKID, SKID_MASS, SKID_LEG = "PUMP SKID.ASM", 6.0, 4.0          # t (an estimate), m
IBC, IBC_MASS, IBC_LEG = "IBC ON PALLET.ASM", 1.1, 2.0
CHAIN = {"grade": 10, "diameter": 13, "wll": 6.7, "wll2": 9.4, "wll4": 14, "colour": "#1E88E5"}
ROPE = {"diameter": 10, "wll": 1.05, "wll2": 1.5, "colour": "green"}
STEEL_TABLE = {                            # an invented company's chains and wire ropes: the tour and the PC check
    "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
    "name": "Example Lifting Ltd chains", "id": "example-lifting-ltd-chains", "version": 1,
    "units": {"mass": "t", "length": "m"}, "source": "invented example",
    "slings": {"chain": {"rows": [{"grade": 10, "diameter": 8, "wll": 2.5, "wll2": 3.55, "wll4": 5.3, "colour": "#1E88E5"},
                                  {"grade": 10, "diameter": 10, "wll": 4, "wll2": 5.6, "wll4": 8, "colour": "#1E88E5",
                                   "default": True}, CHAIN], "lengths": [1, 2, 3, 4, 6]},
               "wire_rope": {"rows": [ROPE, {"diameter": 16, "wll": 2.7, "wll2": 3.85, "wll4": 5.65, "colour": "green",
                                             "default": True}], "lengths": [2, 3, 4]}},
}


def steel_table():
    """``STEEL_TABLE`` as a table (nothing is read from or written to the user's folders)."""
    from ...core import sling_standard as SS
    return SS.read(STEEL_TABLE, "company")


def _part(scene, name: str):
    from .. import build, logic
    for r in build.model_roots(scene):
        for o in logic.descendants(r):
            if o.get(build.PROP_NAME) == name:
                return o
    raise ValueError(f"No part '{name}' in the project: open test_loads.step")


def _rigged(scene, name, part_name, mass, card, eye, spots, row, length, table):
    """A sub-assembly as a load on ``card``, every leg of it the table's ``row`` (what the Size list does), its eyes'
    holes clicked (a ray each, as the window's click), Put on the load."""
    import bpy

    from .. import build, gear_nodes as GN, gear_window as GW, lifting, logic, sling_tables as ST
    part = _part(scene, part_name)
    ld = lifting.new_load(scene, [part], name)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", mass, "ESTIMATE"
    GW.set_load(ld)
    GN.set_graph(ld, card, "card")
    g = GN.graph(ld)
    for n in g.nodes:
        if n["kind"] in ("chain", "wire"):
            new = ST.stamped(n, n["kind"], length=length, std=table, grade=row.get("grade"), diameter=row["diameter"])
            n.clear()
            n.update(new)
    g.touch()
    GN.set_graph(ld, g, "sling")
    GN.select_node(None)
    _update()
    eyes = sorted((o for o in logic.descendants(part) if o.get(build.PROP_NAME) == eye),
                  key=lambda o: (round(o.matrix_world.translation.x, 2), round(o.matrix_world.translation.y, 2)))
    for k, i in enumerate(spots):
        ray = next((r for r in GW.hole_rays(eyes[i]) if r[2] > 1.0), None)
        got, why = GW.pick_ray(bpy.context, ray[0], ray[1]) if ray else (0, "no round hole")
        if got != k + 1:
            raise ValueError(f"Lifting point {k + 1} of {name}: {why or got}")
    GW.put_on(bpy.context, GW.the_load(scene))
    ld = GW.the_load(scene)
    bad = [w for w, s in GW.put_words(ld) if s == "bad"]
    if bad:
        raise ValueError(f"Put on the load, {name}: " + "; ".join(bad))
    return ld


def set_up_example(scene, crane=None, table=None):
    """Both loads rigged from ``table``; with a ``crane`` the skid hangs on its hook. Returns (skid's load, IBC's load);
    ValueError with the plain reason."""
    from .. import lifting, lifting_rig
    from ...core import lifting_set as LS
    table = table or steel_table()
    _rigged(scene, "IBC", IBC, IBC_MASS, LS.template("2 legs", "wire", diameter=10, length=IBC_LEG, wll=1.05, shackle=3.25),
            "LIFTING EYE", (0, 3), ROPE, IBC_LEG, table)
    _rigged(scene, "Pump skid", SKID, SKID_MASS, LS.template("4 legs", diameter=13, length=SKID_LEG, shackle=6.5),
            "PADEYE", (0, 1, 3, 2), CHAIN, SKID_LEG, table)
    L = lifting.plan(scene)
    ibc, skid = (next(x for x in L.loads if x.name == n) for n in ("IBC", "Pump skid"))
    if crane is not None:
        a = lifting.hook_to(scene, crane, lifting.above_load(scene, skid, rigging=True, crane=crane), skid)
        if not a.ok:
            raise ValueError(f"Hook to here: {a.reason}")
        lifting_rig.hang(scene, crane, skid)
        _update()
    return skid, ibc


def legs(scene, name: str) -> list:
    """The chain and wire rope legs of a load's set."""
    from .. import gear_nodes as GN, lifting
    from ...core import lifting_set as LS
    ld = next((x for x in lifting.plan(scene).loads if x.name == name), None)
    _check(ld is not None, f"'{name}' is not a load")
    return [n for n in LS.flatten(GN.graph(ld)).nodes if n["kind"] in ("chain", "wire")]


def tags(scene, name: str) -> list:
    """The coloured tags drawn on a load's gear."""
    from .. import lifting
    ld = next(x for x in lifting.plan(scene).loads if x.name == name)
    return sorted({m.name.split("Gear tag ")[1] for r in ld.rig_objects if r.obj is not None and r.obj.type == "MESH"
                   for m in r.obj.data.materials if m is not None and "Gear tag " in m.name})


def _points(scene, close: bool = False):
    """Both loads and their gear, or (``close``) the ring in the hook with the tag and the first metre of the chains."""
    import numpy as np

    from .. import lifting, lifting_rig
    pts = []
    for ld in lifting.plan(scene).loads:
        gear = [r.obj for r in ld.rig_objects if r.obj is not None]
        obs = [o for o in gear if o.name.startswith(lifting_rig.LINK)] if close else list(lifting.load_parts(ld)) + gear
        if close and ld.name != "Pump skid":
            continue
        for ob in obs:
            M = np.array(ob.matrix_world)
            pts += [(M @ np.r_[np.asarray(c, float), 1.0])[:3] for c in ob.bound_box]
    P = np.array(pts)
    return np.vstack([P, P.min(0) - (0.15, 0.15, 0.55), P.max(0) + (0.15, 0.15, 0.1)]) if close else P


def _check_steel(scene, hung: bool = True):
    from .. import lifting, lifting_rig
    chains, ropes = legs(scene, "Pump skid"), legs(scene, "IBC")
    _check(len(chains) == 4 and len(ropes) == 2, f"{len(chains)} chains and {len(ropes)} ropes: 4 and 2 expected")
    for n, row in [(x, CHAIN) for x in chains] + [(x, ROPE) for x in ropes]:
        _check(all(n.get(k) == v for k, v in row.items()) and n["std"]["name"] == STEEL_TABLE["name"],
               f"a leg is not the table's {row['diameter']} mm row: {n}")
    if hung:
        skid = next(x for x in lifting.plan(scene).loads if x.name == "Pump skid")
        _check(skid.rig_state == "HUNG", f"the skid is not on the hook ({skid.rig_state})")
        red = [c for c in (lifting_rig.result(skid) or {}).get("checks", []) if c.get("status") == "red"]
        _check(not red, f"a red check: {red[:1]}")
        _check(tags(scene, "Pump skid") == [CHAIN["colour"]], f"the chain set's tag: {tags(scene, 'Pump skid')}")
    return "4 chains 13 mm grade 10 (6.7 t a leg, 14 t on the tag), 2 wire ropes 10 mm (1.05 t), from the company's table"


@tour_set("lifting_steel", "Lifting plan, own chains and wire ropes", "test_loads.step", added="0.2.736", order=605.5)
def build_lifting_steel(b: Build):
    """Task 0657e: the skid on the company's chains on the AT-40's hook, the IBC on its wire ropes."""
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", STEEL_CRANE), STEEL_CRANE_AT)
    try:
        set_up_example(sc, c)
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, "Tour lifting steel", lens=50.0, points=_points(sc, close=True))
    _shot(b, "@lifting_steel")


stop("lifting_steel", MOTION, "lifting_steel", "Lifting: own chains, ropes",
     "The pump skid (6 t, invented) hangs on the AT-40 by four chains picked from an invented company's table, 'Example "
     "Lifting Ltd chains': 13 mm, grade 10, 6.7 t a leg, with the company's blue tag on the ring in the hook (the picture). The IBC "
     "beside it stands with two 10 mm wire ropes of the same table on it. The links and the ropes are drawn in the size that was "
     "picked. In 8 Lifting plan > Rigging > Lifting gear… select a chain: its Size row says '13 mm · grade 10 · 6.7 t · blue "
     "tag', the lists hold the table's sizes and lengths, and four alike legs change together. The set is never rated "
     "above what the table says is on the tag (here 14 t for four legs). A company fills in its chains and wire ropes in "
     "Fresing Settings > General > Sling colours and sizes > Edit…; without them the app offers its built-in sizes.",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.736", check=_check_steel, setup=None, models=ALL,
     order=812.7)
