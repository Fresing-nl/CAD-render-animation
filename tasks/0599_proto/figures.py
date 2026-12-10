"""Study 0599 prototype: the three looks as plain arrays, dressed with ``ppe.py``, and as Blender objects.

``today`` (the app's lofted person, task 0155), ``lowpoly`` (0303's mannequin), ``realistic`` (Blender Studio's CC0
Human Base Meshes body fitted to the rig – 0303's fit –, with the face made generic) each give a **figure**:
dict(verts, faces, fmat = material name per face, W, fig, smooth). ``dressed(figure, outfit, …)`` measures it
(``ppe.Body``), makes the kit and returns (skin part, kit part): the figure without what the kit covers or replaces,
and the kit. ``build`` makes the Blender objects on one armature of the rig's 17 bones.

Needs ``HBM`` = the folder with the working files of ``export_hbm.py`` / ``export_head.py`` / ``weights_bpy.py``
(nothing of the bundle is committed).
"""

from __future__ import annotations

import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))

from fresing_render.blender import person_rig as PR          # noqa: E402
from fresing_render.blender import props_scale as PS         # noqa: E402
from fresing_render.core import person_rig as R              # noqa: E402
from fresing_render.core import props_detail as P            # noqa: E402

import lowpoly as LP        # noqa: E402
import ppe                  # noqa: E402
import realistic as RL      # noqa: E402

HBM = os.environ.get("HBM", "")
BI = ppe.BI
CLOTH = ("cloth_", "lp_navy", "lp_orange", "lp_trousers", "lp_hivis", "hivis_", "reflective", "belt")
SKIN = ("skin_", "lp_skin", "rl_skin")


# ---------------------------------------------------------------------------
# the three looks
# ---------------------------------------------------------------------------


def today(height=1.75, outfit="WORKSHOP", lod="DETAILED", look=0) -> dict:
    """The app's own person, bare-headed (the kit brings the hat)."""
    settings = dict(P.PERSON_DEFAULTS, height=height, outfit=outfit, helmet=False, look=look)
    m, lods, mats, W, verts, _keys = PR._arrays(settings)
    keep = 1 if lod == "DETAILED" else 2
    faces, fmat, smooth = [], [], []
    i = 0
    for f in m.faces:
        rows = f if isinstance(f, np.ndarray) else [f]
        for row in rows:
            if lods[i] == keep:
                faces.append(tuple(int(x) for x in row))
                fmat.append(mats[m.mats[i]])
                smooth.append(bool(m.smooth[i]))
            i += 1
    return _compact(dict(verts=np.asarray(verts, float), faces=faces, fmat=fmat, W=np.asarray(W),
                         fig=R.Figure(height), smooth=smooth, kind="today"))


def lowpoly(height=1.75, outfit="WORKSHOP") -> dict:
    d = LP.mannequin(height, outfit, False, False)
    return dict(verts=d["verts"], faces=[tuple(f) for f in d["faces"]], fmat=[d["materials"][i] for i in d["mat"]],
                W=d["W"], fig=R.Figure(height), smooth=[False] * len(d["faces"]), kind="lowpoly")


def _compact(d):
    used = np.zeros(len(d["verts"]), bool)
    for f in d["faces"]:
        used[list(f)] = True
    idx = np.cumsum(used) - 1
    d["faces"] = [tuple(int(idx[i]) for i in f) for f in d["faces"]]
    d["verts"], d["W"] = d["verts"][used], d["W"][used]
    return d


def realistic(body="male", height=1.75, skin="skin_2", face="generic") -> dict:
    """The scanned CC0 body on the rig. ``face``: 'scan' (as it is), 'smooth' (0303: Laplacian smoothing), 'strong'
    (much more smoothing), 'generic' (the face moved onto the bundle's own NON-scan head, "Head - Generic Topology"),
    'own' (onto the app's own lofted head, task 0155's face without a likeness)."""
    w = np.load(os.path.join(HBM, f"{body}_W.npz"))
    co, W = w["co"].astype(float), w["W"]
    src = np.load(os.path.join(HBM, f"GEO-body_{body}_realistic_L0.npz"))
    polys = RL.polys_of(src)
    s = (height / P.REST_HEIGHT * 1.75) / float(co[:, 2].max()) * (0.965 if body == "female" else 1.0)
    fig = R.Figure(height)
    rest = _to_rest(co * s, W, body, fig, s)
    nb = RL.neighbours(len(rest), polys)
    bi = BI["head"]
    hh, _Rh, ht = fig.rest_fk["head"]
    k = fig.k
    facem = (W[:, bi] > 0.5) & (rest[:, 1] < hh[1] - 0.03 * k) & (rest[:, 2] > hh[2] + 0.015 * k) & \
            (rest[:, 2] < ht[2] - 0.04 * k)
    if face == "smooth":
        rest = RL.smooth(rest, facem, nb, rounds=6, amount=0.5)
    elif face == "strong":
        rest = RL.smooth(rest, facem, nb, rounds=40, amount=0.6)
    elif face in ("generic", "own"):
        rest = _wrap_face(rest, polys, W, fig, nb, face, body)
    fmat = ["rl_" + skin] * len(polys)
    verts, faces, Wl = [rest], list(polys), [W]
    n0 = len(rest)
    oneh = np.zeros(len(R.BONES))
    oneh[bi] = 1.0
    shift = np.array((src["co"][:, 0].mean(), 0, 0))
    eyes = []
    for side in "LR":
        e = np.load(os.path.join(HBM, f"GEO-body_{body}_realistic.eye.{side}.npz"))
        ec = _to_rest((e["co"] - shift) * s, np.tile(oneh, (len(e["co"]), 1)), body, fig, s)
        eyes.append((ec, RL.polys_of(e)))
    if face in ("generic", "own"):                         # the eyeballs follow the new face: just behind its lids
        zc = hh[2] + 0.47 * (ht[2] - hh[2])
        for ec, _ep in eyes:
            cen = ec.mean(axis=0)
            near = rest[facem & (np.abs(rest[:, 2] - cen[2]) < 0.012 * k) & (np.abs(rest[:, 0] - cen[0]) < 0.012 * k)]
            if len(near):
                ec += np.array((0.0, float(near[:, 1].min()) + 0.0105 * k - float(ec[:, 1].min()), 0.0))
    for ec, ep in eyes:
        cen = ec.mean(axis=0)
        for p in ep:
            c = ec[list(p)].mean(axis=0)
            faces.append(tuple(i + n0 for i in p))
            fmat.append("rl_iris" if c[1] < cen[1] - 0.009 * s else "rl_sclera")
        verts.append(ec)
        Wl.append(np.tile(oneh, (len(ec), 1)))
        n0 += len(ec)
    return dict(verts=np.concatenate(verts), faces=faces, fmat=fmat, W=np.concatenate(Wl), fig=fig,
                smooth=[True] * len(faces), kind="realistic", n_body=len(rest), facemask=facem)


def _to_rest(co, W, body, fig, s):
    """0303's ``to_rest`` with the scan (and so its landmarks) scaled by ``s`` first: any height keeps its build."""
    fb = {b: (h * s, t * s) for b, (h, t) in RL.fitted_bones(body).items()}
    out = np.zeros_like(co)
    for j, b in enumerate(R.BONES):
        w = W[:, j]
        if not np.any(w):
            continue
        h0, t0 = fb[b]
        h1, _R1, t1 = fig.rest_fk[b]
        d0, d1 = t0 - h0, t1 - h1
        T = RL._turn(d0, d1)
        u = d0 / np.linalg.norm(d0)
        st = np.linalg.norm(d1) / np.linalg.norm(d0)
        S = np.eye(3) + (st - 1.0) * np.outer(u, u)
        out += w[:, None] * ((co - h0) @ (T @ S).T + h1)
    return out


def _own_head_points(fig):
    """Points of the app's own lofted head (skin shapes of the head only, detailed), figure space."""
    d = today(fig.height, "WORKSHOP")
    dom = d["W"].argmax(axis=1)
    hh = fig.rest_fk["head"][0]
    sel = (dom == BI["head"]) & (d["verts"][:, 2] > hh[2])
    used = np.zeros(len(d["verts"]), bool)
    faces = []
    for f, mname in zip(d["faces"], d["fmat"]):
        if mname.startswith("skin_") and all(sel[i] for i in f):
            faces.append(f)
            used[list(f)] = True
    return d["verts"], faces


def _wrap_face(rest, polys, W, fig, nb, face, body):
    """The scan's face replaced by another head's: every face point goes to the nearest point of the target head's
    surface (fitted to the scan's skull box), faded out towards the hairline, the jaw and the ears; then smoothed a
    little. The topology stays the scan's, the shape is the target's."""
    from mathutils.bvhtree import BVHTree
    k = fig.k
    hh, _Rh, ht = fig.rest_fk["head"]
    bi = BI["head"]
    head = (W[:, bi] > 0.5) & (rest[:, 2] > hh[2] + 0.03 * k)
    hp = rest[head]
    lo, hi = hp.min(axis=0), hp.max(axis=0)
    if face == "generic":
        g = np.load(os.path.join(HBM, "head_generic_Real_MALE.npz" if body == "male" else
                                 "head_generic_Real_FEMALE.npz"))
        tv, tf = g["co"].astype(float), RL.polys_of(g)
        tl, th = tv.min(axis=0), tv.max(axis=0)
        # its skull above its jaw line against the scan's: scale per axis on the skull's box
        up = tv[tv[:, 2] > tl[2] + 0.32 * (th[2] - tl[2])]
        ul, uh = up.min(axis=0), up.max(axis=0)
        sc = np.array(((hi[0] - lo[0]) / (uh[0] - ul[0]), (hi[1] - lo[1]) / (uh[1] - ul[1]), 1.0))
        sc[2] = (sc[0] + sc[1]) / 2
        tv = (tv - np.array(((ul[0] + uh[0]) / 2, (ul[1] + uh[1]) / 2, uh[2]))) * sc + \
            np.array(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]))
    else:
        tv, tf = _own_head_points(fig)
        tv = tv.copy()
        up = tv[tv[:, 2] > hh[2] + 0.09 * k]
        used = sorted({i for f in tf for i in f})
        ov = tv[used]
        ol, oh = ov.min(axis=0), ov.max(axis=0)
        sc = np.array(((hi[0] - lo[0]) / (oh[0] - ol[0]), 1.0, 1.0))
        tv = (tv - np.array((0.0, (ol[1] + oh[1]) / 2, 0.0))) * np.array((sc[0], (hi[1] - lo[1]) / (oh[1] - ol[1]), 1.0)) \
            + np.array((0.0, (lo[1] + hi[1]) / 2, 0.0))
    tree = BVHTree.FromPolygons([tuple(v) for v in tv], [tuple(f) for f in tf])
    out = rest.copy()
    # how much of the target each point takes: all of it on the face, none behind the ears and under the jaw
    zc = hh[2] + 0.42 * (ht[2] - hh[2])
    for i in np.nonzero(head)[0]:
        p = rest[i]
        fy = np.clip((hh[1] + 0.012 * k - p[1]) / (0.03 * k), 0.0, 1.0)            # front of the ears
        fz = np.clip((p[2] - (hh[2] + 0.035 * k)) / (0.03 * k), 0.0, 1.0)           # above the jaw's underside
        w = float(fy * fz)
        if w <= 0:
            continue
        hit = tree.find_nearest(tuple(p))
        if hit[0] is None:
            continue
        out[i] = p * (1 - w) + np.array(hit[0]) * w
    facem = head & (rest[:, 1] < hh[1] + 0.012 * k)
    return RL.smooth(out, facem, nb, rounds=3, amount=0.5)


# ---------------------------------------------------------------------------
# dressing a figure
# ---------------------------------------------------------------------------


def body_of(figure) -> ppe.Body:
    n = figure.get("n_body", len(figure["verts"]))
    return ppe.Body(figure["fig"], figure["verts"][:n], figure["W"][:n].argmax(axis=1))


def dressed(figure, outfit="SITE", seed=1, items=None, scheme=None, **colour_over):
    """(skin part, kit part, info): the figure without what the kit covers, and the kit. Both: dict(verts, faces,
    fmat, W, smooth). ``info``: triangles per item, the colours."""
    kind = figure["kind"]
    low = kind == "lowpoly"
    body = body_of(figure)
    kit = ppe.dress(body, outfit, low=low, shell=kind == "realistic", seed=seed, items=items)
    cols = ppe.colours(scheme or kit["scheme"], **colour_over)
    dom = figure["W"].argmax(axis=1)
    fig = figure["fig"]
    k = fig.k
    hands = [BI["l_hand"], BI["r_hand"]]
    feet = [BI["l_foot"], BI["r_foot"]]
    keep_b = [BI["head"], BI["neck"]] + hands
    faces, fmat, smooth = [], [], []
    wrist = {sd: fig.rest_fk[f"{sd}_hand"][0] for sd in "lr"}
    for f, mname, sm in zip(figure["faces"], figure["fmat"], figure["smooth"]):
        d = np.bincount(dom[list(f)], minlength=17).argmax()
        c = figure["verts"][list(f)].mean(axis=0)
        near_wrist = min(np.linalg.norm(c - wrist["l"]), np.linalg.norm(c - wrist["r"])) < 0.035 * k
        if kit["covers"]["body"] and d not in keep_b and not near_wrist and d not in feet:
            continue
        if kit["covers"]["feet"] and (d in feet or (kind == "realistic" and c[2] < 0.1 * k)):
            continue
        if "hands" in kit["recolour"] and (d in hands or near_wrist) and mname.startswith(SKIN):
            mname = "ppe_gloves"
        if "clothes" in kit["recolour"] and mname.startswith(CLOTH) and not mname.startswith(("hivis", "reflective")):
            mname = "ppe_coverall" if not mname.endswith("_dark") else "ppe_trim"
        faces.append(f), fmat.append(mname), smooth.append(sm)
    skin = _compact(dict(verts=figure["verts"], faces=faces, fmat=fmat, W=figure["W"], smooth=smooth))
    kitp = dict(verts=kit["verts"], faces=kit["faces"], fmat=[kit["materials"][i] for i in kit["mat"]], W=kit["W"],
                smooth=list(kit["smooth"]) if not low else [False] * len(kit["faces"]))
    per = {}
    for it, f in zip(kit["item"], kit["faces"]):
        per[kit["items"][it]] = per.get(kit["items"][it], 0) + len(f) - 2
    info = dict(kit_triangles=ppe.triangles(kit["faces"]), skin_triangles=ppe.triangles(skin["faces"]),
                per_item=per, colours=cols, scheme=scheme or kit["scheme"])
    return skin, kitp, info


# ---------------------------------------------------------------------------
# Blender objects
# ---------------------------------------------------------------------------


def lin(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


LP_COLOURS = {"lp_navy": (0.13, 0.17, 0.27), "lp_orange": (0.95, 0.4, 0.07), "lp_trousers": (0.2, 0.2, 0.22),
              "lp_hivis": (0.85, 0.95, 0.1), "lp_helmet_yellow": (0.98, 0.78, 0.06), "lp_helmet_white": (0.92, 0.92, 0.9),
              "lp_boots": (0.07, 0.07, 0.07), "lp_skin": (0.76, 0.57, 0.44), "lp_plain": (0.72, 0.6, 0.42)}
RL_SKIN = {"skin_1": (0.87, 0.69, 0.58), "skin_2": (0.76, 0.57, 0.44), "skin_3": (0.55, 0.38, 0.27),
           "skin_4": (0.36, 0.24, 0.17)}
ROUGH = dict(hat=0.28, lens=0.02, frame=0.3, ears=0.3, earband=0.4, metal=0.3, toecap=0.45, sole=0.8, boots=0.5,
             toggle=0.35, absorber=0.5, zip=0.4)


def simple_mat(name, rgb, rough=0.6, emit=0.0, metallic=0.0, sheen=0.0, glass=False):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*lin(rgb), 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.5
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(rgb), 1.0)
        b.inputs["Emission Strength"].default_value = emit
    if glass:                                            # a clear lens: mostly see-through, a little shine
        b.inputs["Alpha"].default_value = 0.07
    return m


def mat_of(key, cols=None, scheme=""):
    if key.startswith("ppe_"):
        role = key[4:]
        rgb = (cols or ppe.colours())[role]
        name = f"ppe {scheme} {role}"
        if role == "band":                               # retro-reflective tape: light grey, a little glow
            return simple_mat(name, rgb, 0.35, emit=0.12, metallic=0.5)
        if role == "vest":                               # fluorescent: brighter than the light on it
            return simple_mat(name, rgb, 0.7, emit=0.22, sheen=0.3)
        if role == "lens":
            return simple_mat(name, rgb, 0.02, glass=True)
        if role in ("metal",):
            return simple_mat(name, rgb, 0.3, metallic=1.0)
        if role in ("coverall", "trim", "suit", "suit_dark", "lifejacket", "webbing", "webbing2", "strap", "gloves",
                    "cuff", "lanyard", "seal"):
            return simple_mat(name, rgb, 0.85 if role != "seal" else 0.6, sheen=0.35)
        return simple_mat(name, rgb, ROUGH.get(role, 0.5))
    if key in LP_COLOURS:
        return simple_mat(key, LP_COLOURS[key], 0.55)
    if key.startswith("rl_skin"):
        return simple_mat(key, RL_SKIN[key[3:]], 0.55)
    if key == "rl_sclera":
        return simple_mat(key, (0.85, 0.83, 0.8), 0.15)
    if key == "rl_iris":
        return simple_mat(key, (0.12, 0.08, 0.05), 0.1)
    return PS.material(key)


def mesh_from(name, part, cols=None, scheme=""):
    me = bpy.data.meshes.new(name)
    names = sorted(set(part["fmat"]))
    sizes = np.asarray([len(f) for f in part["faces"]], np.int32)
    loops = np.asarray([i for f in part["faces"] for i in f], np.int32)
    me.vertices.add(len(part["verts"]))
    me.vertices.foreach_set("co", np.asarray(part["verts"], np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    me.polygons.foreach_set("loop_total", sizes)
    for nme in names:
        me.materials.append(mat_of(nme, cols, scheme))
    idx = {nme: i for i, nme in enumerate(names)}
    me.polygons.foreach_set("material_index", np.asarray([idx[m] for m in part["fmat"]], np.int32))
    me.polygons.foreach_set("use_smooth", np.asarray(part["smooth"], bool))
    me.update(calc_edges=True)
    me.validate()
    return me


def _groups(ob, W):
    for j, b in enumerate(R.BONES):
        vg = ob.vertex_groups.new(name=b)
        col = W[:, j]
        idx = np.nonzero(col > 1e-4)[0]
        vals = np.round(col[idx], 3)
        for v in np.unique(vals):
            vg.add([int(i) for i in idx[vals == v]], float(v), "REPLACE")


def build(name, skin, kit, fig, cols=None, scheme="", subsurf=0, collection=None):
    """(root object = the skin part, armature, kit object or None)."""
    col = collection or bpy.context.scene.collection
    ob = bpy.data.objects.new(name, mesh_from(name, skin, cols, scheme))
    col.objects.link(ob)
    _groups(ob, skin["W"])
    ad = bpy.data.armatures.new("rig " + name)
    arm = bpy.data.objects.new("rig " + name, ad)
    col.objects.link(arm)
    arm.parent = ob
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for b in R.BONES:
        head, B, ln = fig.rest_matrix(b)
        e = ad.edit_bones.new(b)
        e.head = tuple(head)
        e.tail = tuple(head + B[:, 1] * ln)
        e.align_roll(tuple(B[:, 2]))
    for b in R.BONES:
        if R.PARENT[b]:
            ad.edit_bones[b].parent = ad.edit_bones[R.PARENT[b]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = arm
    if subsurf:
        s = ob.modifiers.new("smooth", "SUBSURF")
        s.levels, s.render_levels = 0, subsurf
    arm.hide_render = True
    arm.hide_viewport = False
    ko = None
    if kit is not None and len(kit["verts"]):
        ko = bpy.data.objects.new(name + " kit", mesh_from(name + " kit", kit, cols, scheme))
        col.objects.link(ko)
        ko.parent = ob
        _groups(ko, kit["W"])
        m2 = ko.modifiers.new("rig", "ARMATURE")
        m2.object = arm
    ob["fig_h"] = fig.height
    return ob, arm, ko


def set_pose(arm, fig, pose):
    for b in R.BONES:
        arm.pose.bones[b].rotation_quaternion = fig.blender_quaternion(pose, b)
    arm.pose.bones["pelvis"].location = fig.blender_location(pose)


def person(name, kind="realistic", outfit="SITE", height=1.75, pose="STANDING", seed=1, subsurf=None, items=None,
           scheme=None, colour_over=None, **kw):
    """One dressed person in the scene. Returns (object, armature, figure dict, info)."""
    figure = {"today": today, "lowpoly": lowpoly, "realistic": realistic}[kind](height=height, **kw)
    if outfit is None:
        skin, kit, info = dict(figure), None, dict(kit_triangles=0, skin_triangles=ppe.triangles(figure["faces"]),
                                                   per_item={}, colours=None, scheme="")
    else:
        skin, kit, info = dressed(figure, outfit, seed, items, scheme, **(colour_over or {}))
    if subsurf is None:
        subsurf = 1 if kind == "realistic" else 0
    ob, arm, ko = build(name, skin, kit, figure["fig"], info["colours"], info["scheme"], subsurf)
    set_pose(arm, figure["fig"], figure["fig"].from_angles(pose) if isinstance(pose, (str, dict)) else pose)
    return ob, arm, figure, info
