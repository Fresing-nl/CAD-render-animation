"""Task 0646: prototypes for the water at the edge, added at run time to the scene the app built (``scenes.py``).
No file of ``fresing_render/`` is changed. Everything reads the app's ONE sea: its rows (``mat["fr_waves"]`` = the
Spec's ``sines``), its clock (the water's ``fr_time`` value, a simple-expression driver: scripts off) and its object.

  wet       the wet band on every structure that goes through the water: darker, glossier, a thin film above the
            drawn water line (the same rows at that spot) that drips, and a band up to the waves' reach
  foam      foam only where something goes DOWN through the water: the water's own shading point looks down (an
            Ambient Occlusion node with its normal turned down, 1.6 m) – a pile, a wall, a hull get a foam line, a
            machine standing on the water plane gets none
  nohullfoam  the app's hull-foam strip hidden (to compare)
  reflect   mirrored rows in front of the quay wall (geometry + shading): the clapotis, 0.9 x, fading over 1.5 peak
            wavelengths from the wall
  shore     the beach under the sea: depth per sea point (a Raycast in Geometry Nodes), the waves tapered with depth
            (shoaling gain, then broken: H <= 0.78 d), the water see-through where shallow (a volume), surf foam, and
            on the sand the run-up (Stockdon 2006) moving with the sea's long rows, wet sand below its reach
  light_off / light_cycles / light_mnee / light_spec   how sunlight reaches the bottom through the see-through water
"""

from __future__ import annotations

import json
import math
import random

import bpy
import numpy as np

from fresing_render.blender import surroundings as su
from fresing_render.core import sea as sea_core

FOAM = sea_core.FOAM
BETA = 1.0 - 1.0 / 1.333          # a refracted ray's sideways turn per unit slope (small slopes)


# ---- the app's sea ---------------------------------------------------------------------------------------------

class Sea:
    def __init__(self, scene):
        self.scene = scene
        self.ob = next(o for o in scene.objects if o.get(su.TAG) == "sea")
        self.mat = self.ob.material_slots[0].material
        self.rows = [tuple(r) for r in json.loads(self.mat.get("fr_waves", "[]"))]
        self.n_own = int(self.mat.get("fr_n_own", len(self.rows)))
        self.loc = self.ob.matrix_world.translation.copy()
        self.hs = sea_core.hs(self.rows)
        self.geom = [r for r in self.rows if 2 * math.pi / r[3] >= sea_core.DRAWN_FROM]
        e = sorted(self.rows, key=lambda r: -r[0] * r[0])
        self.top = e[:10]
        self.tp = 2 * math.pi / sea_core.row_omega(max(self.rows, key=lambda r: r[0] * r[0] / max(r[3], 1e-9) ** 0.5))
        self.lp = 2 * math.pi / max(self.rows, key=lambda r: r[0] * r[0] / max(r[3], 1e-9) ** 0.5)[3]
        self.spec = su.sea_spec(scene.fresing)

    def principled(self):
        return [n for n in self.mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]


def _time(nt, scene, name="0646 time"):
    """A value node = the scene's seconds, by the same simple-expression driver the water's clock has."""
    n = nt.nodes.get(name)
    if n is None:
        n = nt.nodes.new("ShaderNodeValue")
        n.name = name
        su._time_driver(n.outputs[0], "default_value", scene, 1.0)
    return n.outputs[0]


def _heights(b, x, y, t, rows, wall=None, sign=1.0, incident=True):
    """sum amp sin(phase) at (x, y, t) (sockets); ``wall`` = (y_wall, R, L): the rows running towards the wall (dy < 0
    in the sea's coordinates – water on +y) get a mirrored twin R x amp, faded over L from the wall."""
    P = b.comb(x, y, t)
    tot = None
    for r in rows if incident else ():
        tot = b.acc(tot, b.math("SINE", su._row_phase(b, P, r)), r[0] * sign)
    if wall is not None:
        yw, R, L = wall
        refl = None
        for r in rows:
            a, dx, dy, k, ph = r[:5]
            if dy >= -0.05:
                continue
            rr = (a, dx, -dy, k, ph + 2.0 * k * dy * yw) + tuple(r[5:])
            refl = b.acc(refl, b.math("SINE", su._row_phase(b, P, rr)), R * a)
        if refl is not None:
            win = b.math("EXPONENT", b.math("MULTIPLY", b.math("MAXIMUM", b.math("SUBTRACT", y, yw), 0.0), -1.0 / L))
            refl = b.math("MULTIPLY", refl, win)
            tot = refl if tot is None else b.math("ADD", tot, refl)
    return tot


def _mix_into(nt, sock, value, fac, kind="RGBA", blend="MIX"):
    """Puts mix(current input of ``sock``, value, fac) into ``sock``."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = kind
    if kind == "RGBA":
        m.blend_type = blend
    a_in, b_in = (m.inputs[6], m.inputs[7]) if kind == "RGBA" else (m.inputs[2], m.inputs[3])
    if sock.is_linked:
        nt.links.new(sock.links[0].from_socket, a_in)
    else:
        a_in.default_value = sock.default_value
    if isinstance(value, bpy.types.NodeSocket):
        nt.links.new(value, b_in)
    else:
        b_in.default_value = value
    nt.links.new(fac, m.inputs[0])
    out = m.outputs[2] if kind == "RGBA" else m.outputs[0]
    nt.links.new(out, sock)


# ---- wet band --------------------------------------------------------------------------------------------------

def _through_water(scene, sea, extra):
    """Materials of objects that go down through the water plane (not the sea's own, not the model's)."""
    lvl = sea.loc.z
    mats = set()
    for ob in list(scene.objects):
        if ob.type != "MESH" or ob.get(su.TAG) in su.SEA_ROLES or ob == sea.ob or ob.hide_render:
            continue
        if not (ob.get(su.TAG) or ob in extra):
            continue
        bb = [ob.matrix_world @ __import__("mathutils").Vector(c) for c in ob.bound_box]
        if min(v.z for v in bb) < lvl - 0.5 and max(v.z for v in bb) > lvl + 0.1:
            for m in ob.data.materials:
                if m is not None and m.name not in ("FR_env sand",):
                    mats.add(m)
    return mats


def wet(scene, sea, name, extra, wall=None):
    mats = _through_water(scene, sea, extra)
    if name == "shore":
        mats = set()
    reach = max(0.35, 0.75 * sea.hs) * (1.9 if wall else 1.0)
    rows = sea.geom
    n_rows = int(__import__("os").environ.get("P0646_WET_ROWS", "0"))
    if n_rows:                      # the lighter band: only the n rows with the most energy
        rows = sorted(rows, key=lambda r: -r[0] * r[0])[:n_rows]
    for mat in mats:
        nt = mat.node_tree
        b = su._NB(nt)
        pos = b.new("ShaderNodeNewGeometry").outputs["Position"]
        p = b.sep(pos)
        x, y = b.math("SUBTRACT", p["X"], sea.loc.x), b.math("SUBTRACT", p["Y"], sea.loc.y)
        t = _time(nt, scene)
        h = _heights(b, x, y, t, rows, wall=wall)
        above = b.math("SUBTRACT", b.math("SUBTRACT", p["Z"], sea.loc.z), h)      # m above the drawn water here
        drip = b.new("ShaderNodeTexNoise")                                        # long vertical drips
        drip.inputs["Scale"].default_value = 1.0
        drip.inputs["Detail"].default_value = 3.0
        b.put(drip.inputs["Vector"], b.vec("MULTIPLY", pos, (6.0, 6.0, 0.35)))
        d = drip.outputs["Fac"]
        film = b.ramp(above, 0.0, b.math("MULTIPLY_ADD", d, 0.6, 0.05), 1.0, 0.0, smooth=True)
        top = b.math("MULTIPLY_ADD", b.math("SUBTRACT", d, 0.5), 0.6 * reach, sea.loc.z + reach)
        band = b.ramp(p["Z"], b.math("SUBTRACT", top, 0.05), b.math("ADD", top, 0.05), 0.55, 0.0)
        w = b.math("MAXIMUM", film, band)
        for pr in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            _mix_into(nt, pr.inputs["Base Color"], (0.42, 0.42, 0.44, 1.0), w, blend="MULTIPLY")
            _mix_into(nt, pr.inputs["Roughness"], 0.12, w, kind="FLOAT")
            if not pr.inputs["Coat Weight"].is_linked:
                nt.links.new(b.math("MULTIPLY", film, 0.8), pr.inputs["Coat Weight"])
                pr.inputs["Coat Roughness"].default_value = 0.04
    return {"wet_materials": len(mats), "wet_rows": len(rows)}


# ---- foam where something goes down through the water ----------------------------------------------------------

def _water_out(sea):
    """The water's last Principled (the one whose Base Color the foam is mixed into)."""
    return sea.principled()[-1]


def _through_objects(scene, sea, extra):
    """Objects that go DOWN through the water: lowest point below the deepest trough (still level - 0.75 Hs - 0.5 m)
    and reaching above the still level. A machine standing on the water plane is not one of them."""
    import mathutils
    lvl = sea.loc.z
    out = []
    for ob in list(scene.objects):
        if ob.type != "MESH" or ob.get(su.TAG) in su.SEA_ROLES or ob == sea.ob or ob.hide_render:
            continue
        bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
        if min(v.z for v in bb) < lvl - 0.75 * sea.hs - 0.5 and max(v.z for v in bb) > lvl - 0.2:
            out.append(ob)
    return out


def foam(scene, sea, extra, width=1.4):
    """Foam where a structure goes down through the water: the sea's points' distance to those structures
    (Geometry Proximity in Geometry Nodes, one attribute 'fr_edge'), a lace that drifts and breathes with the clock."""
    obs = _through_objects(scene, sea, extra)
    coll = bpy.data.collections.new("0646 through water")
    for ob in obs:
        coll.objects.link(ob)
    g, gi, go = _gn_group("0646 edge distance")
    b = su._NB(g)
    ci = b.new("GeometryNodeCollectionInfo")
    ci.transform_space = "RELATIVE"
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = False
    real = b.new("GeometryNodeRealizeInstances")
    g.links.new(ci.outputs[0], real.inputs[0])
    gp = b.new("GeometryNodeProximity")
    gp.target_element = "FACES"
    g.links.new(real.outputs[0], gp.inputs["Target"] if "Target" in gp.inputs else gp.inputs[0])
    pos = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    if "Source Position" in gp.inputs:      # measured in the plane: a structure's side, wherever the crest is
        b.put(gp.inputs["Source Position"], b.comb(pos["X"], pos["Y"], 0.0))
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    store.inputs["Name"].default_value = "fr_edge"
    g.links.new(gi.outputs[0], store.inputs["Geometry"])
    g.links.new(gp.outputs["Distance"], store.inputs["Value"])
    g.links.new(store.outputs[0], go.inputs[0])
    mod = sea.ob.modifiers.new("0646 edge", "NODES")
    mod.node_group = g
    nt = sea.mat.node_tree
    b = su._NB(nt)
    dist = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_edge").outputs["Fac"]
    contact = b.ramp(dist, 0.15, width, 1.0, 0.0, smooth=True)
    return _foam_lace(scene, sea, nt, b, contact, {"foam_objects": len(obs), "foam_width_m": width})


def foam_ao(scene, sea, distance=1.6, samples=8):
    """The other way, kept to compare: the water's shading point looks down (Ambient Occlusion, normal down)."""
    nt = sea.mat.node_tree
    b = su._NB(nt)
    ao = b.new("ShaderNodeAmbientOcclusion")
    ao.samples = samples
    ao.inside = False
    ao.only_local = False
    ao.inputs["Distance"].default_value = distance
    b.put(ao.inputs["Normal"], b.comb(0.0, 0.0, -1.0))
    occl = b.math("SUBTRACT", 1.0, ao.outputs["AO"])
    contact = b.ramp(occl, 0.06, 0.42, 0.0, 1.0, smooth=True)
    return _foam_lace(scene, sea, nt, b, contact, {"foam_ao_samples": samples, "foam_distance_m": distance})


def _foam_lace(scene, sea, nt, b, contact, notes):
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    t = _time(nt, scene)
    lace = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    lace.inputs["Scale"].default_value = 1.6
    lace.inputs["Detail"].default_value = 9.0
    lace.inputs["Roughness"].default_value = 0.7
    b.put(lace.inputs["Vector"], co)
    b.put(lace.inputs["W"], b.math("MULTIPLY", t, 0.22))
    # how much foam a still structure gets: waves must break against it – next to none in a calm harbour (Bft 3),
    # a broken lace at Bft 5, a full rim from Bft 7 (the sea's own wind, mat["fr_bft"])
    bft = float(sea.mat.get("fr_bft", 3.0))
    sf = float(sea_core.smoothstep(2.5, 7.0, bft))
    lo = 0.64 - 0.22 * sf
    l = b.ramp(lace.outputs["Fac"], lo, lo + 0.12, 0.0, 1.0)
    f = b.math("MULTIPLY", b.math("MULTIPLY", contact, l), min(1.0, 0.25 + sf))
    notes["foam_strength"] = round(sf, 2)
    sea.mat["fr_0646_edge"] = 1
    pr = _water_out(sea)
    _mix_into(nt, pr.inputs["Base Color"], (*FOAM, 1.0), f)
    _mix_into(nt, pr.inputs["Roughness"], 0.6, f, kind="FLOAT")
    return notes


def no_hull_foam(scene):
    n = 0
    for ob in scene.objects:
        if ob.get(su.TAG) in ("hull_foam",):
            ob.hide_render = ob.hide_viewport = True
            n += 1
    return {"hull_foam_hidden": n}


# ---- reflected waves at a wall ---------------------------------------------------------------------------------

def _gn_group(name):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = g.nodes.new("NodeGroupInput")
    go = g.nodes.new("NodeGroupOutput")
    return g, gi, go


def reflect(scene, sea, wall_y_world, R=0.9):
    yw = wall_y_world - sea.loc.y
    L = 1.5 * sea.lp
    # geometry: the geometry rows' mirrored twins added to the drawn height
    g, gi, go = _gn_group("0646 reflect")
    b = su._NB(g)
    pos = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    t = b.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    sp = b.new("GeometryNodeSetPosition")
    g.links.new(gi.outputs[0], sp.inputs["Geometry"])
    rows = [r for r in sea.geom]
    refl = _heights(b, pos["X"], pos["Y"], t, rows, wall=(yw, R, L), incident=False)
    b.put(sp.inputs["Offset"], b.comb(0.0, 0.0, refl))
    g.links.new(sp.outputs[0], go.inputs[0])
    mod = sea.ob.modifiers.new("0646 reflect", "NODES")
    mod.node_group = g
    # shading: all rows' twins as a bump on the water's normal
    nt = sea.mat.node_tree
    b = su._NB(nt)
    co = b.sep(b.new("ShaderNodeTexCoord").outputs["Object"])
    t = _time(nt, scene)
    srows = sea.rows
    n_s = int(__import__("os").environ.get("P0646_REFL_ROWS", "0"))
    if n_s:                         # the lighter reflection: only the n strongest rows' twins in the shading
        srows = sorted(srows, key=lambda r: -r[0] * r[0])[:n_s]
    hr = _heights(b, co["X"], co["Y"], t, srows, wall=(yw, R, L), incident=False)
    pr = _water_out(sea)
    bump = b.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    bump.inputs["Strength"].default_value = 1.0
    b.put(bump.inputs["Height"], hr)
    if pr.inputs["Normal"].is_linked:
        nt.links.new(pr.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], pr.inputs["Normal"])
    return {"reflect_R": R, "reflect_fade_m": round(L, 1), "reflect_rows_geometry": len(rows),
            "reflect_rows_shading": len(srows), "wall": (yw, R, L)}


# ---- the shore --------------------------------------------------------------------------------------------------

def _depth_gn(sea, beach, hs, l0):
    """Depth below the still water at every sea point (Raycast down onto the beach) and the waves tapered with it:
    f = min(shoaling gain (d / (0.2 L0))^-1/4 >= 1, 0.78 d / Hs) – the drawn height x f; stored as 'fr_depth'."""
    g, gi, go = _gn_group("0646 shore depth")
    b = su._NB(g)
    pos_n = b.new("GeometryNodeInputPosition").outputs[0]
    pos = b.sep(pos_n)
    oi = b.new("GeometryNodeObjectInfo")
    oi.transform_space = "RELATIVE"
    oi.inputs["Object"].default_value = beach
    rc = b.new("GeometryNodeRaycast")
    g.links.new(oi.outputs["Geometry"], rc.inputs["Target Geometry"])
    b.put(rc.inputs["Source Position"], b.comb(pos["X"], pos["Y"], 60.0))
    rc.inputs["Ray Direction"].default_value = (0.0, 0.0, -1.0)
    rc.inputs["Ray Length"].default_value = 200.0
    hitz = b.sep(rc.outputs["Hit Position"])["Z"]
    depth = b.math("SUBTRACT", 0.0, hitz)
    sw = b.new("GeometryNodeSwitch", input_type="FLOAT")
    g.links.new(rc.outputs["Is Hit"], sw.inputs["Switch"])
    sw.inputs["False"].default_value = 1000.0
    g.links.new(depth, sw.inputs["True"])
    d = sw.outputs[0]
    gain = b.math("MAXIMUM", b.math("POWER", b.math("DIVIDE", b.math("MAXIMUM", d, 0.05), 0.2 * l0), -0.25), 1.0)
    gain = b.math("MINIMUM", gain, 1.6)
    brk = b.math("DIVIDE", b.math("MULTIPLY", b.math("MAXIMUM", d, 0.0), 0.78), max(hs, 0.05))
    f = b.math("MINIMUM", gain, brk)
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    store.inputs["Name"].default_value = "fr_depth"
    g.links.new(gi.outputs[0], store.inputs["Geometry"])
    b.put(store.inputs["Value"], d)
    sp = b.new("GeometryNodeSetPosition")
    g.links.new(store.outputs[0], sp.inputs["Geometry"])
    b.put(sp.inputs["Position"], b.comb(pos["X"], pos["Y"], b.math("MULTIPLY", pos["Z"], f)))
    g.links.new(sp.outputs[0], go.inputs[0])
    return g


def stockdon(hs, tp, slope):
    """Run-up R2 % (m above still water), set-up and swash (Stockdon et al. 2006, as given by the search sources)."""
    l0 = 9.81 * tp * tp / (2 * math.pi)
    hl = math.sqrt(hs * l0)
    setup = 0.35 * slope * hl
    swash = math.sqrt(hl * hl * (0.563 * slope * slope + 0.004))
    return 1.1 * (setup + swash / 2.0), setup, swash


def shore(scene, sea, beach, clarity, light="off"):
    from scenes import SHORE
    hs, tp = sea.hs, sea.tp
    l0 = 9.81 * tp * tp / (2 * math.pi)
    r2, setup, swash = stockdon(hs, tp, SHORE["slope"])
    mod = sea.ob.modifiers.new("0646 shore", "NODES")
    mod.node_group = _depth_gn(sea, beach, hs, l0)
    sea.ob.visible_shadow = True
    nt = sea.mat.node_tree
    b = su._NB(nt)
    dep = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_depth").outputs["Fac"]
    pr = _water_out(sea)
    # the normals tapered like the heights (the bump's input normal = the waves' slopes)
    gain = b.math("MINIMUM", b.math("MAXIMUM", b.math("POWER", b.math("DIVIDE", b.math("MAXIMUM", dep, 0.05),
                                                                         0.2 * l0), -0.25), 1.0), 1.6)
    f = b.math("MINIMUM", gain, b.math("DIVIDE", b.math("MULTIPLY", b.math("MAXIMUM", dep, 0.0), 0.78), hs))
    for bump in [n for n in nt.nodes if n.type == "BUMP"][:1]:
        if bump.inputs["Normal"].is_linked:
            src = bump.inputs["Normal"].links[0].from_socket
            mix = b.new("ShaderNodeMix", data_type="VECTOR")
            nt.links.new(b.math("MINIMUM", f, 1.0), mix.inputs[0])
            mix.inputs[4].default_value = (0.0, 0.0, 1.0)
            nt.links.new(src, mix.inputs[5])
            nt.links.new(b.vec("NORMALIZE", mix.outputs[1]), bump.inputs["Normal"])
    # surf: crests whiten where they break (d < ~1.6 Hs), white water in the inner surf, a line at the edge
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    cs = b.sep(co)
    t = _time(nt, scene)
    h = _heights(b, cs["X"], cs["Y"], t, sea.top)
    crest = b.ramp(b.math("MULTIPLY", h, f), 0.15 * hs, 0.45 * hs, 0.0, 1.0, smooth=True)
    breaking = b.ramp(dep, 0.4, 1.7 * hs, 1.0, 0.0)
    lace = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    lace.inputs["Scale"].default_value = 0.9
    lace.inputs["Detail"].default_value = 10.0
    lace.inputs["Roughness"].default_value = 0.72
    b.put(lace.inputs["Vector"], co)
    b.put(lace.inputs["W"], b.math("MULTIPLY", t, 0.3))
    lc = b.ramp(lace.outputs["Fac"], 0.45, 0.62, 0.0, 1.0)
    inner = b.ramp(dep, 0.05, 0.6 * hs, 0.5, 0.0)
    surf = b.math("MULTIPLY", b.math("MAXIMUM", b.math("MULTIPLY", crest, breaking), inner), lc)
    _mix_into(nt, pr.inputs["Base Color"], (*FOAM, 1.0), surf)
    _mix_into(nt, pr.inputs["Roughness"], 0.6, surf, kind="FLOAT")
    # see-through where shallow: a transmissive twin of the water, mixed in by depth, and a volume below the sheet
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    surface_src = out.inputs["Surface"].links[0].from_socket
    tw = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tw.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)   # the colour comes from the water body below
    for k in ("Roughness", "Normal"):
        if pr.inputs[k].is_linked:
            nt.links.new(pr.inputs[k].links[0].from_socket, tw.inputs[k])
    tw.inputs["IOR"].default_value = 1.333
    tw.inputs["Transmission Weight"].default_value = 1.0
    seethrough = b.math("MULTIPLY", b.ramp(dep, 0.3 * clarity, 1.2 * clarity, 1.0, 0.0, smooth=True),
                        b.math("SUBTRACT", 1.0, surf))
    # from below the normal fed to the twin must turn with the face (Cycles turns only its own: 0597 piece U)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    if tw.inputs["Normal"].is_linked:
        n_src = tw.inputs["Normal"].links[0].from_socket
        flip = b.vec("SCALE", n_src, scale=b.math("MULTIPLY_ADD", geo.outputs["Backfacing"], -2.0, 1.0))
        nt.links.new(flip, tw.inputs["Normal"])
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(seethrough, ms.inputs[0])
    nt.links.new(surface_src, ms.inputs[1])
    nt.links.new(tw.outputs[0], ms.inputs[2])
    # how shadow rays (the sun's light on the bottom) pass the sheet
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    final = ms.outputs[0]
    notes = {"runup_R2_m": round(r2, 2), "setup_m": round(setup, 2), "swash_m": round(swash, 2),
             "hs_m": round(hs, 2), "tp_s": round(tp, 2), "L0_m": round(l0, 1)}
    if light in ("off", "spec"):
        if light == "spec":
            pat, n_rows = _spec_light(b, nt, sea, scene)
            nt.links.new(pat, tr.inputs["Color"])
            notes["light_rows"] = n_rows
        ms2 = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], ms2.inputs[0])
        nt.links.new(final, ms2.inputs[1])
        nt.links.new(tr.outputs[0], ms2.inputs[2])
        final = ms2.outputs[0]
    elif light == "mnee":
        # MNEE needs a light OBJECT; the app's outdoor sun is the sky texture's sun disc. So: a sun lamp aimed like the
        # sky's sun, the sky's own disc off (no second sun), the lamp flagged for shadow caustics.
        sky = next((nd for nd in scene.world.node_tree.nodes if nd.type == "TEX_SKY"), None)
        e = sky.sun_elevation if sky is not None and hasattr(sky, "sun_elevation") else math.radians(35.0)
        r = sky.sun_rotation if sky is not None and hasattr(sky, "sun_rotation") else 0.0
        if sky is not None and hasattr(sky, "sun_disc"):
            sky.sun_disc = False
        lamp = bpy.data.lights.new("0646 sun", "SUN")
        lamp.energy = 4.0
        lamp.angle = math.radians(0.545)
        lamp.cycles.is_caustics_light = True
        lob = bpy.data.objects.new("0646 sun", lamp)
        scene.collection.objects.link(lob)
        lob.rotation_euler = (math.pi / 2 - e, 0.0, r + math.pi / 2)
        sea.ob.cycles.is_caustics_caster = True
        beach.cycles.is_caustics_receiver = True
        notes["mnee_lights"] = 1
        notes["mnee_sky_sun_off"] = bool(sky is not None and hasattr(sky, "sun_disc"))
    nt.links.new(final, out.inputs["Surface"])
    if __import__("os").environ.get("P0646_NO_VOLUME"):
        # the cheaper way: no water body; the see-through sheet itself tints what is seen through it by the depth
        notes["volume"] = False
        tint_col = b.new("ShaderNodeMix", data_type="RGBA")
        nt.links.new(b.ramp(dep, 0.0, 1.2 * clarity, 0.0, 1.0), tint_col.inputs[0])
        tint_col.inputs[6].default_value = (0.92, 0.98, 0.96, 1.0)
        tint_col.inputs[7].default_value = (0.18, 0.52, 0.52, 1.0)
        nt.links.new(tint_col.outputs[2], tw.inputs["Base Color"])
        _sand(scene, sea, beach, r2, setup, swash)
        return notes
    # the water body below the sheet: absorbs (red first) and glows faintly in the water's colour (the haze)
    sigma = sea_core.absorption(clarity)          # the app's clarity: 5 % left after the clarity's distance
    tint = (0.3, 0.82, 0.78)                     # red goes first
    mu = [sigma * (1.0 - c) / (1.0 - 0.82) for c in tint]      # green keeps the app's sigma
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*tint, 1.0)
    lpv = nt.nodes.new("ShaderNodeLightPath")             # light on its way down loses less than a sight line (0597 U)
    nt.links.new(b.math("MULTIPLY", b.math("MULTIPLY_ADD", lpv.outputs["Is Camera Ray"], 0.7, 0.3),
                        sigma / (1.0 - 0.82)), va.inputs["Density"])
    ve = nt.nodes.new("ShaderNodeEmission")
    deep = sea.mat.get("fr_deep", sea_core.DEEP)
    glow = 2.5                                    # far water looks like today's deep colour x this (lit by the day)
    ve.inputs["Color"].default_value = (*[min(d * glow * m, 1.0) for d, m in zip(deep, mu)], 1.0)
    ve.inputs["Strength"].default_value = 1.0
    av = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(va.outputs[0], av.inputs[0])
    nt.links.new(ve.outputs[0], av.inputs[1])
    nt.links.new(av.outputs[0], out.inputs["Volume"])
    # the sand: wet below the run-up's reach, a glossy film and a foam line at the moving swash edge
    _sand(scene, sea, beach, r2, setup, swash)
    return notes


def _sand(scene, sea, beach, r2, setup, swash):
    mat = beach.data.materials[0]
    nt = mat.node_tree
    b = su._NB(nt)
    pos = b.new("ShaderNodeNewGeometry").outputs["Position"]
    p = b.sep(pos)
    t = _time(nt, scene)
    # the swash edge: still water + set-up + the swash x the long rows' height where they reach the beach, 1/4 period
    # late (a moving line that follows the wave groups; Stockdon's swash is ~ the 2 % range)
    xo = b.math("SUBTRACT", p["X"], sea.loc.x)
    long_rows = sea.top[:6]
    y_edge = 120.0 - sea.loc.y
    h = _heights(b, xo, y_edge, b.math("SUBTRACT", t, 0.25 * sea.tp), long_rows)
    sig = math.sqrt(sum(r[0] ** 2 for r in long_rows) / 2.0)
    edge = b.math("ADD", b.math("MULTIPLY", b.math("MAXIMUM", h, -1.2 * sig), 0.5 * swash / max(sig, 1e-3)),
                  sea.loc.z + setup)
    zr = b.math("SUBTRACT", p["Z"], edge)                    # m above the swash edge now
    wob = b.new("ShaderNodeTexNoise")
    wob.inputs["Scale"].default_value = 0.35
    b.put(wob.inputs["Vector"], pos)
    zr = b.math("MULTIPLY_ADD", b.math("SUBTRACT", wob.outputs["Fac"], 0.5), 0.12, zr)
    sheet = b.ramp(zr, -0.08, 0.0, 1.0, 0.0)                  # a thin sheet of water behind the edge: glossy
    line = b.math("MULTIPLY", b.ramp(zr, -0.06, -0.015, 0.0, 1.0), b.ramp(zr, -0.015, 0.0, 1.0, 0.0))
    lace = b.new("ShaderNodeTexNoise")
    lace.inputs["Scale"].default_value = 3.0
    lace.inputs["Detail"].default_value = 8.0
    b.put(lace.inputs["Vector"], pos)
    line = b.math("MULTIPLY", line, b.ramp(lace.outputs["Fac"], 0.4, 0.6, 0.3, 1.0))
    wetz = b.math("SUBTRACT", p["Z"], sea.loc.z + r2)
    wet_ = b.ramp(wetz, -0.15, 0.1, 1.0, 0.0, smooth=True)    # wet sand up to the run-up's reach (drains for minutes)
    under = b.ramp(zr, -0.3, -0.05, 1.0, 0.0)
    wet_all = b.math("MAXIMUM", wet_, under)
    for pr in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
        _mix_into(nt, pr.inputs["Base Color"], (0.55, 0.52, 0.5, 1.0), wet_all, blend="MULTIPLY")
        _mix_into(nt, pr.inputs["Roughness"], 0.35, wet_, kind="FLOAT")
        _mix_into(nt, pr.inputs["Roughness"], 0.04, sheet, kind="FLOAT")
        _mix_into(nt, pr.inputs["Base Color"], (*FOAM, 1.0), line)


# ---- a light pattern worked out from the Spec ------------------------------------------------------------------

from proto_rows import short_rows  # noqa: E402


def _spec_light(b, nt, sea, scene):
    """I = 1 / |det(I + beta D H)|: the sun's light on a point D m below the surface, focused by the surface's
    curvature H (the Spec's rows and their tail) – computed where the shadow ray crosses the sheet, D = its length."""
    rows = list(sea.rows) + (short_rows(sea.spec) if sea.spec is not None else [])
    co = b.sep(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"])
    t = _time(nt, scene)
    P = b.comb(co["X"], co["Y"], t)
    hxx = hxy = hyy = None
    for r in rows:
        a, dx, dy, k = r[:4]
        s = b.math("SINE", su._row_phase(b, P, r))
        c = -a * k * k
        hxx = b.acc(hxx, s, c * dx * dx)
        hxy = b.acc(hxy, s, c * dx * dy)
        hyy = b.acc(hyy, s, c * dy * dy)
    lp = nt.nodes.new("ShaderNodeLightPath")
    D = b.math("MINIMUM", lp.outputs["Ray Length"], 30.0)
    bd = b.math("MULTIPLY", D, BETA)
    jxx = b.math("MULTIPLY_ADD", hxx, bd, 1.0)
    jyy = b.math("MULTIPLY_ADD", hyy, bd, 1.0)
    jxy = b.math("MULTIPLY", hxy, bd)
    det = b.math("ABSOLUTE", b.math("SUBTRACT", b.math("MULTIPLY", jxx, jyy), b.math("MULTIPLY", jxy, jxy)))
    inten = b.math("MINIMUM", b.math("DIVIDE", 1.0, b.math("MAXIMUM", det, 0.18)), 5.0)
    # the pattern's mean by depth, measured on these rows (light_mean.py): divided out, so the bottom gets the sun's
    # light on average – the pattern only moves it about
    means = _pattern_means(rows)
    fc = nt.nodes.new("ShaderNodeFloatCurve")
    cv = fc.mapping.curves[0]
    pts = sorted(means.items())
    cv.points[0].location = (0.0, means[pts[0][0]] / 3.0)
    cv.points[1].location = (1.0, pts[-1][1] / 3.0)
    for d, m in pts:
        cv.points.new(d / 30.0, m / 3.0)
    fc.mapping.update()
    b.put(fc.inputs["Value"], b.math("DIVIDE", D, 30.0))
    inten = b.math("DIVIDE", inten, b.math("MAXIMUM", b.math("MULTIPLY", fc.outputs[0], 3.0), 0.05))
    return b.comb(inten, inten, inten), len(rows)


def _pattern_means(rows, n=20000):
    r = np.random.default_rng(1)
    x, y, t = r.uniform(0, 500, n), r.uniform(0, 500, n), r.uniform(0, 300, n)
    hxx = np.zeros(n)
    hxy = np.zeros(n)
    hyy = np.zeros(n)
    for row in rows:
        a, dx, dy, k, ph = row[:5]
        sn = np.sin(k * (dx * x + dy * y) + ph - sea_core.row_omega(row) * t) * (-a * k * k)
        hxx += sn * dx * dx
        hxy += sn * dx * dy
        hyy += sn * dy * dy
    out = {}
    for d in (0.25, 1, 2, 3, 4, 6, 8, 12, 20, 30):
        bd = BETA * d
        det = np.abs((1 + bd * hxx) * (1 + bd * hyy) - (bd * hxy) ** 2)
        out[d] = float(np.minimum(1 / np.maximum(det, 0.18), 5.0).mean())
    return out


# ---- entry -----------------------------------------------------------------------------------------------------

def apply(scene, name, protos, extra):
    bpy.context.view_layer.update()      # new objects (the sea, the piles) have no world matrix until an update
    sea = Sea(scene)
    notes = {"sea_hs_m": round(sea.hs, 2), "sea_rows": len(sea.rows)}
    wall = None
    if "reflect" in protos and name == "quay":
        floor = next(o for o in scene.objects if o.get(su.TAG) == "floor")
        yw = max((floor.matrix_world @ __import__("mathutils").Vector(c)).y for c in floor.bound_box)
        notes.update(reflect(scene, sea, yw))
        wall = notes.pop("wall")
    if "nohullfoam" in protos:
        notes.update(no_hull_foam(scene))
    if "foam" in protos:
        notes.update(foam(scene, sea, extra))
    if "foamao" in protos:
        notes.update(foam_ao(scene, sea))
    if "wet" in protos:
        notes.update(wet(scene, sea, name, extra, wall=wall))
    if "shore" in protos:
        light = next((p.split("_", 1)[1] for p in protos if p.startswith("light_")), "off")
        notes.update(shore(scene, sea, extra[0], scene.fresing.sea_clarity, light))
        if light == "cycles":
            scene.cycles.caustics_refractive = True
        notes["light"] = light
    return notes
