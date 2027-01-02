"""Outdoor's editable block buildings. Prepare the replacement mesh before touching the scene."""
from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import block_body as body, block_building as bb, building_shape as shape
from ..core.building import BuildingError
from . import buildings, compat, make_place, maker_roads, maker_site as site, maker_workshop

BODY = "fr_block_body"
SOURCE = "fr_block_source"


def picked(scene):
    ob = scene.objects.get(scene.fresing.maker.block_pick)
    return ob if ob and BODY in ob else None


def read(ob):
    try:
        data = json.loads(ob[BODY])
        if isinstance(data["blocks"], list) and isinstance(data["edits"], dict):
            return data
    except (ValueError, KeyError, TypeError):
        pass
    raise BuildingError("This building's original shape cannot be read.")


def choose(scene, ob, side="", slot=""):
    mk = scene.fresing.maker
    mk.fitting_slot = slot
    mk.block_pick, mk.block_side = ob.name, side


def recipe(scene, blocks):
    mk = scene.fresing.maker
    country = make_place.made(scene).get("country", "")
    kind, style = bb.choices(blocks, "" if mk.block_kind == "guess" else mk.block_kind,
                             "" if mk.block_style == "guess" else mk.block_style, country)
    return dict(blocks=blocks, kind=kind, style=style, edits={}, number=1+int(
        abs(sum(x*17 + y*31 for x, y, z in blocks[0]["v"]))) % 100000)


def _site(scene, blocks, ignore, current):
    points = np.concatenate([b["v"] for b in blocks])
    lo, hi = points.min(0), points.max(0)
    centre = (lo[:2]+hi[:2])/2
    terrain = site.terrain(scene)
    height = 0.

    def sample(x, y):
        # The map building's pad disappears when its Workshop walls go.
        if ignore is not None:
            return site.S._ground(terrain, np.atleast_1d(x), np.atleast_1d(y), skip=(ignore.stamp_id,))
        return terrain.height(x, y)

    if terrain is not None:
        xy = points[points[:, 2] < body.EPS, :2]
        if len(xy):
            height = float(np.max(sample(xy[:, 0], xy[:, 1])))

    def ground(x, y):
        return float(np.asarray(sample(x, y)).item()) - height

    street = min((shape.to_edge(centre, a, b) for r in maker_roads.roads(scene)
                  for a, b in zip(r.points, r.points[1:])), default=(None, None))[1]
    near = []
    ws = maker_workshop.get(scene)
    for b in site.buildings(scene):
        if b is ignore:
            continue
        for ring in b.polys:
            x0, y0, x1, y1 = shape.bbox(ring)
            if x1 < lo[0]-2 or x0 > hi[0]+2 or y1 < lo[1]-2 or y0 > hi[1]+2:
                continue
            near.append((ring, b.level-height+max(ws.room(r).eaves for r in b.rooms)))
    for ob in scene.objects:
        if ob == current or BODY not in ob:
            continue
        for b in read(ob)["blocks"]:
            v = np.array(b["v"])
            if np.any(v[:, :2].min(0) > hi[:2]+2) or np.any(v[:, :2].max(0) < lo[:2]-2):
                continue
            solid = body.m.Manifold(body.m.Mesh64(v, np.array(b["t"], dtype=np.uint64)))
            near.extend((ring.tolist(), float(v[:, 2].max()+ob.location.z-height))
                        for ring in solid.project().to_polygons())
    return height, dict(ground=ground if terrain else None, street=street, neighbours=near)


def build(scene, data, ob=None, *, source=None, replace=None, require=None):
    """One undo step belongs to the calling operator. A failed fit leaves the old mesh intact."""
    why = compat.blocked(scene)
    if why or maker_workshop.locked(scene):
        raise BuildingError(why or "The Client view is locked.")
    if replace:
        _check_empty(scene, replace)
    height, options = _site(scene, data["blocks"], replace, ob)
    used = set()
    d = bb.draw(fittings=data.get("fittings"), used=used,
                **{key: data[key] for key in ("blocks", "kind", "style", "number", "edits")}, **options)
    if require and require not in used:
        raise BuildingError(" ".join(sorted(d.said)) or "Pick a matching opening on a clear wall first.")
    text = json.dumps(data, separators=(",", ":"), allow_nan=False)
    me = buildings.mesh("Building from a shape", d.whole(), d.number)
    if ob is None:
        ob = bpy.data.objects.new(bb.KINDS[data["kind"]], me)
        scene.collection.objects.link(ob)
    else:
        old = ob.data
        ob.data = me
        if not old.users:
            bpy.data.meshes.remove(old)
    from . import own_distance
    own_distance.attach(ob)
    ob.location.z = height
    ob[BODY] = text
    ob["fr_slots"] = "\n".join(d.slots)
    if source is not None:
        ob[SOURCE] = source
        source.hide_set(True)
        source.hide_render = True
    if replace:
        try:
            site.remove(scene, replace.id)
        except Exception:
            bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.meshes.remove(me)
            raise
    choose(scene, ob)
    return ob, sorted(d.said)


def remove(scene, ob):
    if compat.blocked(scene) or maker_workshop.locked(scene):
        raise BuildingError("This project is locked.")
    source = ob.get(SOURCE)
    if source:
        source.hide_render = read(ob)["hidden"]
        source.hide_set(False)
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if not me.users:
        bpy.data.meshes.remove(me)
    scene.fresing.maker.block_pick = ""


def from_mesh(context, ob):
    """Bake world transforms including reflected STEP instances. Weld seams at a micron."""
    if not ob or ob.type != "MESH" or BODY in ob or ob.library or ob.hide_get():
        raise BuildingError("Pick a visible closed mesh or a plain STEP block.")
    evaluated = ob.evaluated_get(context.evaluated_depsgraph_get())
    me = evaluated.data
    if len(me.loop_triangles) > 20000 or not len(me.loop_triangles):
        raise BuildingError("Pick a closed block with at most 20,000 triangles.")
    matrix = evaluated.matrix_world
    v = np.array([tuple(matrix @ p.co) for p in me.vertices])
    t = np.array([tuple(p.vertices) for p in me.loop_triangles])
    if matrix.to_3x3().determinant() < 0:
        t = t[:, ::-1]
    v[:, 2] -= v[:, 2].min()
    _, at, weld = np.unique(v.round(6), axis=0, return_index=True, return_inverse=True)
    block = dict(v=v[at].tolist(), t=weld.ravel()[t].tolist())
    data = recipe(context.scene, [block])
    data["hidden"] = ob.hide_render
    return build(context.scene, data, source=ob)


def _check_empty(scene, b):
    from ..core import workshop_halls as halls
    ws = maker_workshop.get(scene)
    left = site.W.duplicate(ws)
    halls.remove(left, b)
    if (site.machines_in(scene, b) or any(len(getattr(left, k)) != len(getattr(ws, k))
                                        for k in ("columns", "mezzanines", "markings", "cranes"))
            or len(halls._things(left)) != len(halls._things(ws))
            or set(r.id for r in ws.rooms) - set(r.id for r in left.rooms) - set(b.rooms)):
        raise BuildingError("This building contains other work. Pick an empty map house.")


def from_map(scene, b):
    """Replace only the selected site building, preserving roof profiles and open yards."""
    if b is None:
        raise BuildingError("Pick a house in the map first.")
    frames = site.W.room_frames(maker_workshop.get(scene))
    if any(r not in frames for r in b.rooms):
        raise BuildingError("Close the outline of this house first.")
    blocks = [body.room_block(frames[r], b.level) for r in b.rooms if frames[r].roof != "open"]
    if not blocks:
        raise BuildingError("This is an open yard. Pick a house with a roof.")
    return build(scene, recipe(scene, blocks), replace=b)


def example(scene):
    data = recipe(scene, [body.box(12, 0, 22, 8, 6.5), body.box(22, 2, 30, 8, 3.5)])
    data.update(kind="office", style="quay_office", edits={"1.0.0": "gate"})
    return build(scene, data)[0]


def check_example(scene):
    ob = next((o for o in scene.objects if BODY in o), None)
    if not ob or len(read(ob)["blocks"]) != 2:
        raise RuntimeError("The two wings are missing.")
    slots = ob["fr_slots"].splitlines()
    if any(s.startswith("1.6.0/") for s in slots) or not any(s.startswith("0.0.1/0/") for s in slots):
        raise RuntimeError("Check the shared wall and the windows above the door.")
    return "Two joined blocks with windows upstairs and a closed joint."
