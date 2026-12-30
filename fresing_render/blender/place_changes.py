"""The pieces a real-place switch removes (1025). Read on Make and at handover, never on redraw."""

import base64
import json
import zlib
from collections import Counter

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import place_fit as PF
from ..core.words import plural
from . import ground_pieces, maker_falls, maker_roads, maker_scatter, maker_terrain, maker_water, maker_workshop, place_far


def collections(scene):
    from . import make_place
    for top in make_place._parts(scene):
        yield top
        yield from (c for c in top.children_recursive if place_far.TAG not in c)
    home = ground_pieces._home(scene)
    if home:
        yield home


def _part(ob):
    if maker_workshop.TAG in ob:
        part = ob[maker_workshop.TAG]
        return part.split()[0], part
    for tag, kind in ((maker_terrain.TAG, "ground"), (maker_roads.TAG, "road"), (maker_water.TAG, "water"),
                      (maker_falls.TAG, "fall"), (maker_scatter.TAG, "plant"), (ground_pieces.TAG, "ground"),
                      (maker_workshop.LAMP_TAG, "lamp"), (place_far.TAG, "far land")):
        if tag in ob:
            value = ob[tag]
            if tag == maker_terrain.TAG:
                value = tuple(value)
            return kind, f"{kind} {value}"
    return "extra", ob.name


def keep_own(scene):
    """As on a workshop rebuild, duplicates are independent pieces. Never delete
    a user's own object just because the active collection happened to be ours."""
    maker_workshop._copies_out(scene)
    for coll in collections(scene):
        for ob in list(coll.objects):
            if _part(ob)[0] == "extra" and not any(k.startswith("fr_") for k in ob.keys()):
                if ob.name not in scene.collection.objects:
                    scene.collection.objects.link(ob)
                coll.objects.unlink(ob)


def faces(me):
    indices = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", indices)
    return indices


def _colour(ob):
    if ob.type != "MESH":
        return None
    slots = tuple((s.link, s.material.name_full if s.material else "") for s in ob.material_slots)
    return [PF._crc(slots), PF._crc(faces(ob.data).tobytes())]


def pieces(scene):
    """Use the maker's part id, not a Blender pointer (a file may travel).
    A second piece with the same tag is a copy, never a replacement in the table."""
    seen = set()
    for coll in collections(scene):
        for ob in coll.objects:
            kind, key = _part(ob)
            if key in seen:
                key += "/" + ob.name
            yield key, kind, ob
            seen.add(key)


def stamp(scene, d):
    items = {}
    for key, kind, ob in pieces(scene):
        flags = (ob.name, tuple(ob.location), tuple(ob.rotation_euler), tuple(ob.scale),
                 ob.hide_render, ob.hide_viewport, ob.hide_get(view_layer=scene.view_layers[0]))
        items[key] = [kind, PF._crc(flags), _colour(ob)]
    d.update(pieces=items, groups={c.name: [c.hide_render, c.hide_viewport] for c in collections(scene)},
             drops=maker_falls.F.to_text(maker_falls.choices(scene)))
    tiles = maker_terrain.tiles(scene)
    if tiles:
        d["ground_slots"] = [m.name if m else "" for m in tiles[0].data.materials[:maker_terrain.MATS]]
    if maker_workshop.has_workshop(scene):
        d["detail"] = maker_workshop.detail(scene)
    return d


def different(a, b):
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def changed(was, now):
    rows = PF.changed(was, now)
    if "pieces" not in was:
        return rows + ["any colours or parts changed by hand in this earlier place"]
    if was.get("drops") != now.get("drops"):
        rows.append("waterfalls or rapids")
    if was.get("detail") != now.get("detail") and not rows:
        rows.append("building detail")
    a, b = was["pieces"], now["pieces"]
    counts = Counter()
    for key in sorted(different(a, b)):
        kind = (a.get(key) or b[key])[0]
        if key in a and key in b and a[key][2] != b[key][2]:
            counts[f"{kind} colour"] += 1
        elif not rows or key in a and key in b:
            counts["changed part"] += 1
    if was.get("groups") != now.get("groups") and not rows and not counts:
        rows.append("changes to collections")
    return rows + [plural(n, label) for label, n in counts.items()]


def boxes(scene, was, now):
    """Bounds for the view only. For a removed piece show where it stood."""
    from mathutils import Vector
    from . import maker_site

    before, after = was.get("pieces", {}), now["pieces"]
    keys = different(before, after)
    rooms = different(was.get("rooms", {}), now.get("rooms", {}))
    for b in maker_site.buildings(scene):
        if rooms.intersection(b.rooms):
            keys.update("wall " + w for w in b.walls)
            keys.update("roof " + r for r in b.rooms)
    keys.update("road " + r for r in different(was.get("stamps", {}), now.get("stamps", {})))
    live = {k: ob for k, kind, ob in pieces(scene)}
    found = [live[k] for k in keys if k in live]
    if not found:
        found = maker_terrain.tiles(scene) or list(live.values())
    for ob in found:
        corners = np.array([ob.matrix_world @ Vector(v) for v in ob.bound_box])
        yield corners.min(axis=0) - 0.15, corners.max(axis=0) + 0.15


@persistent
def before_save(*_args):
    """Roads, ground and water are emptied on save. Carry only changed assignments
    through their refill in the existing place record. Buildings keep their meshes."""
    from . import compat, make_place
    for scene in bpy.data.scenes:
        if make_place.MADE not in scene or compat.blocked(scene):
            continue
        data = make_place.made(scene)
        was = data.get("stamp", {})
        overrides = {}
        for key, kind, ob in pieces(scene):
            if kind not in ("ground", "road", "extra", "water", "fall") or ob.type != "MESH":
                continue
            original = was.get("pieces", {}).get(key)
            if not original or original[2] == _colour(ob) or not ob.data.polygons:
                continue
            slots = [[slot.link, slot.material.name if slot.material else ""] for slot in ob.material_slots]
            indices = faces(ob.data).astype("<i4", copy=False)
            overrides[ob.name] = [slots, base64.b64encode(zlib.compress(indices.tobytes())).decode("ascii")]
            if maker_terrain.TAG in ob:
                # The first tile supplies every tile's materials on refill. Don't let
                # the terrain builder rewrite a user's own shader as the ground mix.
                for i, name in enumerate(was.get("ground_slots", [])):
                    if i < len(ob.data.materials) and name in bpy.data.materials and ob.data.materials[i] != bpy.data.materials[name]:
                        mat = ob.data.materials[i]
                        if mat:
                            ob.data.materials.append(mat)
                        ob.data.materials[i] = bpy.data.materials[name]
        if overrides:
            data["colours"] = overrides
            scene[make_place.MADE] = json.dumps(data)


@persistent
def after_refill(*_args):
    from . import compat, make_place
    for scene in bpy.data.scenes:
        if make_place.MADE not in scene or compat.blocked(scene):
            continue
        data = make_place.made(scene)
        overrides = data.pop("colours", {})
        if not overrides:
            continue
        for name, (slots, packed) in overrides.items():
            ob = scene.objects.get(name)
            if not ob or ob.type != "MESH":
                continue
            me = ob.data
            size = len(me.polygons) * 4
            try:
                raw = zlib.decompressobj().decompress(base64.b64decode(packed), size + 1)
            except (ValueError, zlib.error):
                continue
            if len(raw) != size:
                continue
            for i, (link, name) in enumerate(slots):
                mat = bpy.data.materials.get(name) if name else None
                if i >= len(me.materials):
                    me.materials.append(mat)
                slot = ob.material_slots[i]
                if slot.link != link:
                    slot.link = link
                if slot.material != mat:
                    slot.material = mat
            me.polygons.foreach_set("material_index", np.frombuffer(raw, "<i4"))
            me.update()
        scene[make_place.MADE] = json.dumps(data)
