"""The pieces a real-place switch removes (1025). Read on Make and at handover, never on redraw.

One record, one rule (1031b): a bridge, quay, fence or garden has its settings in the stamp's ``extras``
(``core/place_fit.stamp``) and its drawn object in ``pieces`` here. What follows a change of settings by itself – the mesh
and looks of a changed piece, a river's own water under a waterfall – is not named a second time."""

import base64
import json
import zlib
from collections import Counter

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector

from ..core import extra_pieces as X
from ..core import place_fit as PF
from ..core.words import plural
from . import ground_pieces, maker_extras, maker_falls, maker_roads, maker_scatter, maker_terrain, maker_things, maker_water, maker_workshop, place_far


FILLED = ("ground", "road", "extra", "piece", "water", "fall")       # emptied by a save, written again after it


def collections(scene):
    from . import make_place
    for top in make_place._parts(scene):
        yield top
        yield from (c for c in top.children_recursive if place_far.TAG not in c and place_far.EMPTY not in c)
    home = ground_pieces._home(scene)
    if home:
        yield home


def _part(ob):
    if ob.get(maker_workshop.TAG):
        part = ob[maker_workshop.TAG]
        return part.split()[0], part
    for tag, kind in ((maker_terrain.TAG, "ground"), (maker_roads.TAG, "road"), (maker_water.TAG, "water"),
                      (maker_falls.TAG, "fall"), (maker_extras.TAG, "piece"), (maker_things.TAG, "thing"), (maker_scatter.TAG, "plant"), (ground_pieces.TAG, "ground"),
                      (maker_workshop.LAMP_TAG, "lamp"), (place_far.TAG, "far land")):
        if tag in ob:
            value = ob[tag]
            if tag == maker_terrain.TAG:
                value = tuple(value)
            return kind, f"{kind} {value}"
    return "extra", ob.name


def _personal(coll, ob, kind, workshop):
    if kind != "extra":
        return False
    # A model or prop can have its own Fresing tags. The known collections
    # only own the specific parts above. Other makers tag their own extras.
    known = (maker_terrain.COLL_TAG, maker_roads.COLL_TAG, maker_water.COLL_TAG, maker_falls.COLL_TAG,
             maker_scatter.COLL_TAG, maker_extras.COLL_TAG, maker_things.COLL_TAG, ground_pieces.TAG)
    return coll == workshop or any(k in coll for k in known) or not any(k.startswith("fr_") for k in ob.keys())


def keep_own(scene):
    """As on a workshop rebuild, duplicates are independent pieces. Never delete
    a user's own object just because the active collection happened to be ours."""
    maker_workshop._copies_out(scene)
    workshop = maker_workshop.collection(scene, make=False)
    for coll in collections(scene):
        for ob in list(coll.objects):
            kind, _ = _part(ob)
            if _personal(coll, ob, kind, workshop):
                if ob.name not in scene.collection.objects:
                    scene.collection.objects.link(ob)
                coll.objects.unlink(ob)


def faces(me):
    indices = np.empty(len(me.polygons), np.int32)
    # The polygon accessor visits every face individually, even in a hedge with
    # millions of leaves. Read the same contiguous face attribute when present.
    attr = me.attributes.get("material_index")
    if attr and attr.domain == "FACE" and attr.data_type == "INT":
        attr.data.foreach_get("value", indices)
    else:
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
    copies = set(maker_workshop.copies(scene))
    workshop = maker_workshop.collection(scene, make=False)
    for coll in collections(scene):
        for ob in coll.objects:
            kind, key = _part(ob)
            if ob in copies or _personal(coll, ob, kind, workshop):
                continue
            if key in seen:
                key += "/" + ob.name
            yield key, kind, ob
            seen.add(key)


def _assignment(scene, ob, original, age_changed=False):
    """Keep automatic wear and the ground following a house out of the colour counts."""
    colour = _colour(ob)
    if not original and maker_roads.TAG in ob and colour:
        defaults = {*maker_roads.MAT_NAMES, maker_roads.MAT_WHITE, maker_roads.MAT_CONCRETE,
                    *(name for name, _, _ in maker_roads.LOOKS)}
        if any(s.material and s.material.name not in defaults for s in ob.material_slots):
            return [*colour, "hand"]
    if not original or not colour or colour == original[2] or not original[2]:
        return colour
    if maker_workshop.TAG in ob and age_changed and all(maker_workshop.ours(s.material) for s in ob.material_slots):
        # The builder swaps its own looks with the weather. Keep the actual
        # assignment in the job comparison even when the question groups them.
        return [*colour, "weather"]
    if maker_terrain.TAG in ob and colour[0] == original[2][0]:
        t = maker_terrain.current(scene)
        if t and tuple(ob[maker_terrain.TAG]) in t.tile_ids():
            arr = maker_terrain._arrays(t, *ob[maker_terrain.TAG])
            expected = maker_terrain._slot_indices(ob.data, arr)
            if np.array_equal(expected, faces(ob.data)):
                return original[2]
    if maker_extras.TAG in ob and _as_drawn(scene, ob):
        return original[2]
    if maker_water.TAG in ob and all(s.link == "DATA" and s.material and s.material.get(maker_water.MAT_TAG) == ob[maker_water.TAG]
                                     for s in ob.material_slots):
        return original[2]                                   # (its own water: a fall, a drop or the wind changed its waves)
    return colour


def _as_drawn(scene, ob) -> bool:
    """A bridge, quay, fence or garden wears what its maker gives it now (the ground under it may have changed)."""
    t = maker_terrain.current(scene)
    st = t.stamp(str(ob[maker_extras.TAG])) if t else None
    s = X.shape(t, st) if isinstance(st, X.DRAWN) else None
    if s is None:
        return False
    looks = [maker_extras._look(k, False) for k in s.looks]
    return ([(m.link, m.material) for m in ob.material_slots] == [("DATA", m) for m in looks]
            and np.array_equal(np.asarray(s.look, np.int32), faces(ob.data)))


def kept(scene) -> dict:
    """What the place looked like when it was made, in today's form."""
    from . import make_place
    return PF.read_stamp(make_place.made(scene).get("stamp"))


def stamp(scene, d, fresh):
    was = {} if fresh else kept(scene)
    age_changed = was.get("weather") != d.get("weather")
    items = {}
    for key, kind, ob in pieces(scene):
        flags = (ob.name, tuple(ob.location), tuple(ob.rotation_euler), tuple(ob.scale),
                 tuple(ob.rotation_quaternion), ob.rotation_mode, ob.hide_render, ob.hide_viewport,
                 tuple(ob.hide_get(view_layer=layer) for layer in scene.view_layers))
        items[key] = [kind, PF._crc(flags), _assignment(scene, ob, was.get("pieces", {}).get(key), age_changed)]
    d.update(pieces=items, groups={c.name: [c.hide_render, c.hide_viewport] for c in collections(scene)},
             falls=PF.falls_number(maker_falls.F.to_text(maker_falls.choices(scene))))
    tiles = maker_terrain.tiles(scene)
    if tiles:
        d["ground_slots"] = [m.name if m else "" for m in tiles[0].data.materials[:maker_terrain.MATS]]
    if (ws := maker_workshop.get(scene)) is not None:
        d["detail"] = maker_workshop.detail(scene)
        d["wall_settings"] = {"wall " + w.id: PF._crc(PF._plain(vars(w))) for w in ws.walls}
        d["workshop_name"] = ws.name
    return d


def different(a, b):
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def _word(kind, key):
    """"hedge" for the piece "hedge 3", else the kind."""
    return (key.split()[1:2] or [kind])[0] if kind == "piece" else kind


def changed(was, now):
    was, now = PF.read_stamp(was), PF.read_stamp(now)
    rows = PF.changed(was, now)
    if "pieces" not in was:
        return rows + ["any colours or parts changed by hand in this earlier place"]
    if was.get("detail") != now.get("detail") and not rows:
        rows.append("building detail")
    if was.get("workshop_name") != now.get("workshop_name") and not rows:
        rows.append("the building name")
    a, b = was["pieces"], now["pieces"]
    counts = Counter()
    named = {"piece " + k for k in different(was.get("extras", {}), now.get("extras", {}))}
    for key in sorted(different(a, b) - named):
        kind = _word((a.get(key) or b[key])[0], key)
        if key not in a and b[key][2] and b[key][2][-1] == "hand":
            counts[f"{kind} colour"] += 1
        elif key in a and key in b and a[key][2] != b[key][2]:
            if not (b[key][2] and b[key][2][-1] == "weather"):
                counts[f"{kind} colour"] += 1
            elif a[key][1] != b[key][1]:
                counts["changed part"] += 1
        elif (not rows or (a.get(key) or b[key])[0] == "thing" or key in a and key in b or key in now.get("wall_settings", {})
              or kind in ("floor", "roof") and key.partition(" ")[2] in now.get("rooms", {})):
            counts["changed part"] += 1
    if was.get("groups") != now.get("groups") and not rows and not counts:
        rows.append("changes to collections")
    return rows + [plural(n, label) for label, n in counts.items()]


def _box(ob):
    corners = np.array([ob.matrix_world @ Vector(v) for v in ob.bound_box])
    return corners.min(axis=0) - 0.15, corners.max(axis=0) + 0.15


def bounds(scene):
    """Where to look for a deleted piece. Decimetres suffice for an outline."""
    return {key: np.rint(np.array(_box(ob)) * 10).astype(int).tolist()
            for key, kind, ob in pieces(scene) if ob.type == "MESH" and ob.data.vertices}


def boxes(scene, made, now):
    """Bounds for the view only. For a removed piece show where it stood."""
    from . import maker_site

    was, now = PF.read_stamp(made.get("stamp")), PF.read_stamp(now)
    before, after = was.get("pieces", {}), now["pieces"]
    keys = different(before, after)
    keys.update(different(was.get("wall_settings", {}), now.get("wall_settings", {})))
    rooms = different(was.get("rooms", {}), now.get("rooms", {}))
    for b in maker_site.buildings(scene):
        if rooms.intersection(b.rooms):
            keys.update("wall " + w for w in b.walls)
            keys.update("roof " + r for r in b.rooms)
    keys.update(k + r for r in different(was.get("stamps", {}), now.get("stamps", {})) for k in ("road ", "water "))
    keys.update("piece " + r for r in different(was.get("extras", {}), now.get("extras", {})))
    live = {k: ob for k, kind, ob in pieces(scene)}
    found = [live[k] for k in keys if k in live]
    saved = made.get("bounds", {})
    gone = (keys - live.keys()) & saved.keys()
    for key in gone:
        yield np.asarray(saved[key]) / 10
    if not found and not gone:
        found = maker_terrain.tiles(scene) or list(live.values())
    for ob in found:
        yield _box(ob)


@persistent
def before_save(*_args):
    """Roads, ground and water are emptied on save. Carry only changed assignments
    through their refill in the existing place record. Buildings keep their meshes."""
    from . import compat, make_place, place_open
    place_open.finish()
    for scene in bpy.data.scenes:
        if make_place.MADE not in scene or compat.blocked(scene):
            continue
        data = make_place.made(scene)
        was = PF.read_stamp(data.get("stamp"))
        overrides = {}
        for key, kind, ob in pieces(scene):
            if kind not in FILLED or ob.type != "MESH":
                continue
            original = was.get("pieces", {}).get(key)
            # A road drawn after Make has no original entry to compare with.
            if not ob.data.polygons or (original and original[2] == _assignment(scene, ob, original)):
                continue
            if not original and kind in ("water", "fall"):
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
        for key, kind, ob in pieces(scene):
            if ob.name not in overrides or kind not in FILLED:
                continue
            slots, packed = overrides[ob.name]
            if ob.type != "MESH":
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
                if name and mat is None:
                    continue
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


@persistent
def failed_save(*_args):
    """A failed Save As skips save_post. Refill before applying face assignments."""
    from . import make_place
    if any(make_place.made(s).get("colours") for s in bpy.data.scenes):
        maker_terrain.refill_empty()
        after_refill()
