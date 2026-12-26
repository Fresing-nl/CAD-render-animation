"""Study 0597 W: the fast boat (a planing RIB / crew boat) – its scene, today and round 2.

Today's app: Vessel at work > Ahead stops at 20 kn, the wake is Kelvin's 19.5° wedge whatever the boat's length, the
boat lies level at its draught at rest. Round 2 here: the narrow V from the Froude number (``wake2.kelvin2``), the
planing boat trimmed and lifted (``plane``), the trough behind the transom and the rooster tail where it closes –
as white and a bump in the water's shader (``shader2`` ``fast``), and as REAL shape in the sea's own mesh: a Geometry
Nodes modifier after the app's "Waves" that cuts the faces behind the boat fine (the sea's mesh is 2.45 % of the
distance from the camera's foot point: 0.3–0.65 m beside a boat 25 m away) and moves them by the same
``wake2.trough`` (``trough_modifier``) – so the hollow rides the waves.

    taskset -c 2,3 ~/venv/bin/python tasks/0597/wake/fast.py <work> [rib|crew] [today|round2] [tag] [view,view…]
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene2 as S2  # noqa: E402
import shader2  # noqa: E402
import wake2 as W  # noqa: E402

KNOTS = float(os.environ.get("W_FAST_KNOTS", "20"))     # both sides at the app's limit; W_FAST_KNOTS=25 tries round 2 faster
SEA_TYPE = "FJORD"          # sheltered water (Beaufort 2): where a RIB runs 25 kn; the wake reads clearly
TODAY_KNOTS = 20.0          # the app's limit (Weather & time > Vessel speed, max 20)
PROPS = {"rib": ((0.0, 0.42, 0.42), (0.0, -0.42, 0.42)),            # two outboards (ahead of the transom, port, Ø)
         "crew": ((0.4, 1.5, 0.9), (0.4, -1.5, 0.9))}
TRIM = math.radians(4.5)    # a planing boat's running trim, bow up (by eye; 3–6° is usual)
RISE = 0.4                  # x draught at rest: how far it lifts
VIEWS = {   # eye, at in hull half-lengths / metres above the water (x from the transom to the bow), lens
    "quarter": ((-5.2, -2.9, 1.55), (-0.9, 0.0, 0.05), 30.0),
    "wide": ((-13.0, -6.5, 4.2), (-3.0, 0.0, 0.0), 28.0),
    "close": ((-3.3, -1.5, 1.0), (-1.3, 0.0, 0.0), 32.0),
    "high": ((-9.0, -0.5, 14.0), (-9.0, 0.0, 0.0), 24.0),
}


def boat_hull(scene, kind: str) -> W.Hull:
    lay = S2.layout(scene)
    return W.Hull(length=2.0 * float(lay["hl"]), hb=float(lay["hb"]), props=PROPS[kind],
                  foam_fade=float(scene.fresing.sea.foam_fade))


def open_boat(work: str, kind: str, weather: str = "CLEAR_DAY", quality: str = "LOW"):
    """The boat's project with the app's sea (North Sea type), Ahead at the app's limit, the bow to +x."""
    sc = S2.open_project(os.path.join(work, "boat", f"boat_{kind}.blend"))
    notes = S2.prepare(sc, sea_type=SEA_TYPE, knots=TODAY_KNOTS, weather=weather, quality=quality,
                       cache=os.path.join(work, "cache"), overrides={"bow": "POS_X"})
    return sc, notes


def plane(ship: S2.Ship, hull: W.Hull, U: float, draught: float) -> None:
    p = float(W.planing(U, hull))
    ship.trim, ship.rise = TRIM * p, RISE * draught * p


def trough_modifier(scene, ship: S2.Ship, hull: W.Hull, U: float, levels: int = 2):
    """The trough and the rooster tail as shape of the sea's own mesh: a modifier "W trough" after the app's own.
    The faces up to 2.2 trough lengths behind the transom and 2.2 half beams beside the track are cut ``levels``
    times finer and moved by ``wake2.trough`` (the same nodes as the shader's, on a Geometry Nodes tree)."""
    import bpy
    from fresing_render.blender import surroundings as S
    sea = shader2.sea_object(scene)
    old = sea.modifiers.get("W trough")
    if old is not None:
        sea.modifiers.remove(old)
    nt = bpy.data.node_groups.new("W trough", "GeometryNodeTree")
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    b = S._NB(nt)
    info = nt.nodes.new("GeometryNodeObjectInfo")
    info.transform_space = "RELATIVE"
    info.inputs["Object"].default_value = ship.empty
    inv = nt.nodes.new("FunctionNodeInvertMatrix")
    nt.links.new(info.outputs["Transform"], inv.inputs[0])
    pos = nt.nodes.new("GeometryNodeInputPosition")
    tp = nt.nodes.new("FunctionNodeTransformPoint")
    nt.links.new(pos.outputs[0], tp.inputs["Vector"])
    nt.links.new(inv.outputs[0], tp.inputs["Transform"])
    loc = b.sep(tp.outputs[0])
    xs = b.math("SUBTRACT", b.math("MULTIPLY", loc["X"], -ship.sign), ship.hl)     # m behind the transom
    d = b.math("MULTIPLY", loc["Y"], ship.sign)
    fr = hull.froude(U)
    Lt = (W.TROUGH_LEN[0] + W.TROUGH_LEN[1] * fr) * hull.hb
    box = b.math("MULTIPLY", b.math("MULTIPLY", b.math("GREATER_THAN", xs, -0.6), b.math("LESS_THAN", xs, 2.2 * Lt)),
                 b.math("LESS_THAN", b.math("ABSOLUTE", d), 2.2 * hull.hb))
    sepg = nt.nodes.new("GeometryNodeSeparateGeometry")
    sepg.domain = "FACE"
    nt.links.new(gi.outputs[0], sepg.inputs["Geometry"])
    nt.links.new(box, sepg.inputs["Selection"])
    sub = nt.nodes.new("GeometryNodeSubdivideMesh")
    sub.inputs["Level"].default_value = levels
    nt.links.new(sepg.outputs["Selection"], sub.inputs["Mesh"])
    th, _tw = shader2.trough_nodes(b, d, xs, float(U), hull)
    setp = nt.nodes.new("GeometryNodeSetPosition")
    nt.links.new(sub.outputs["Mesh"], setp.inputs["Geometry"])
    nt.links.new(b.comb(0.0, 0.0, th), setp.inputs["Offset"])
    join = nt.nodes.new("GeometryNodeJoinGeometry")
    nt.links.new(setp.outputs["Geometry"], join.inputs["Geometry"])
    nt.links.new(sepg.outputs["Inverted"], join.inputs["Geometry"])
    nt.links.new(join.outputs["Geometry"], go.inputs[0])
    mod = sea.modifiers.new("W trough", "NODES")
    mod.node_group = nt
    return mod


def setup(work: str, kind: str, mode: str, weather: str = "CLEAR_DAY", seconds: float = 150.0, mesh: bool = True):
    """The scene of one picture: (scene, ship or None, notes). ``mode`` today: the app as it is (20 kn). round2: the
    boat really sails 25 kn along +x (its transom ends at the place it was built), the map, the fast wake."""
    import scenarios
    sc, notes = open_boat(work, kind, weather)
    hull = boat_hull(sc, kind)
    notes.update(kind=kind, mode=mode, waterline_length_m=hull.length, half_beam_m=hull.hb)
    ship = None
    if mode == "round2":
        U = KNOTS * W.KNOT
        notes.update(knots=KNOTS, froude=round(float(hull.froude(U)), 2),
                     wake_angle_deg=round(math.degrees(float(W.wake_angle(hull.froude(U)))), 1))
        hl = hull.length / 2
        tr = scenarios.straight(hl, KNOTS, seconds)
        ship = S2.Ship(sc)                          # (the hull's middle ends where the model was built)
        tr = W.Track(tr.t, tr.x + (ship.mid0[0] - tr.x[-1]), tr.y + ship.mid0[1], tr.psi, tr.u)
        sx, sy = tr.stern(hl)
        m = W.passage_map(tr.t, sx, sy, tr.u, texel=0.5 if kind == "rib" else 1.0, reach=60.0 if kind == "rib" else 150.0,
                          extend=2 * hl)
        notes["map"] = m.info
        cfg = S2.round2_cfg(sc, m, os.path.join(work, "maps"), "fast_" + kind, fast=True, hull=hull)
        cfg["hull"] = hull
        shader2.install(sc, cfg)
        import bpy
        plane(ship, hull, U, 0.45 if kind == "rib" else 1.25)
        ship.set(tr, m, seconds)
        sc["fr_vw_ahead"] = KNOTS
        if mesh:
            trough_modifier(sc, ship, hull, U)
        # today's belt of hull foam grows 0.35 m per knot whatever the boat's size (9 m wide round a RIB at 25 kn):
        # a planing hull throws spray, it has no belt of foam – left out in round 2
        for ob in sc.objects:
            if ob.get("fr_env") == "hull_foam":
                ob.hide_render = ob.hide_viewport = True
        bpy.context.view_layer.update()
    else:
        notes.update(knots=TODAY_KNOTS)
    S2.set_time(sc, seconds)
    return sc, ship, notes


def view(sc, name: str):
    lay = S2.layout(sc)
    hl = float(lay["hl"])
    lvl = S2.waterline(sc)
    eye, at, lens = VIEWS[name]
    return S2.camera(sc, (hl + eye[0] * hl, eye[1] * hl, lvl + eye[2] * hl), (hl + at[0] * hl, at[1] * hl, lvl + at[2] * hl),
                     lens=lens)


def main(work, kind="rib", mode="round2", tag="", views="quarter", w=640, h=360, samples=12):
    for k, v in json.loads(os.environ.get("W_OVERRIDE", "{}")).items():
        mod, name = k.split(".")
        setattr({"shader2": shader2, "wake2": W}[mod], name, tuple(v) if isinstance(v, list) else v)
    sc, ship, notes = setup(work, kind, mode, mesh=os.environ.get("W_MESH", "1") == "1")
    S2.cycles(sc, w, h, samples, threads=2)
    for v in views.split(","):
        view(sc, v)
        name = f"fast_{kind}_{v}_{mode}{('_' + tag) if tag else ''}.jpg"
        notes[v + "_render_s"] = S2.render(sc, os.path.join(HERE, "trials", name))
    print(json.dumps(notes), flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.endswith(".py")]
    main(*a[:5])
