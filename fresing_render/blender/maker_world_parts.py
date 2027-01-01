"""Draw the optional Real place passes in the disposable builder scene."""
from __future__ import annotations

import bpy
import numpy as np
from bpy.props import BoolProperty, IntProperty

from ..core import place_details as D

TAG = "fr_place_details"
KEY = "fr_place_source"
MAKER_PROPS = {
    "place_detail_"+key: BoolProperty(name=title, default=True,
        description=f"{title} on the next Make. Turn off to keep the simpler drawing of this part")
    for key, title in D.PARTS.items()
}
MAKER_PROPS["place_month"] = IntProperty(name="Month", min=1, max=12, default=6,
    description="Month of the year for snow, leaves and water on the next Make. January is 1")


def options(mk):
    return D.Options(frozenset(key for key in D.PARTS if getattr(mk, "place_detail_"+key)), mk.place_month)


def material(key, kind):
    from ..core import ways_small, place_forecourt
    from ..core.waterway_things.mesh import LOOKS
    name = f"FR place {kind} {key}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    finish = place_forecourt.FINISH if kind == "drive" else ways_small.FINISH
    if key in finish:
        rgb, rough, _ = finish[key]
        colour = tuple((v/255.)**2.2 for v in bytes.fromhex(rgb))
    else:
        colour, rough, _ = LOOKS.get(key, LOOKS["concrete"])
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour,1)
    mat.roughness = rough
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    bs.inputs["Roughness"].default_value = rough
    if key in ("steel","iron","zinc"):
        bs.inputs["Metallic"].default_value = .7
    return mat


def _mesh(piece, water):
    me = bpy.data.meshes.new("FR place "+piece.name)
    co = np.asarray(piece.vertices, np.float32)
    faces = piece.faces
    counts = np.fromiter(map(len,faces),np.int32)
    loops = np.concatenate(faces).astype(np.int32)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index",loops)
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start",(np.cumsum(counts)-counts).astype(np.int32))
    looks = [piece.finishes] if isinstance(piece.finishes,str) else piece.finishes
    keys = dict.fromkeys(looks)
    for i,k in enumerate(keys):
        keys[k] = i
        me.materials.append(water if k == "water" and water else material(k,piece.kind))
    if len(keys) > 1:
        me.polygons.foreach_set("material_index",np.fromiter((keys[k] for k in looks),np.int32))
    for k,v in piece.attrs.items():
        a = np.asarray(v,np.float32)
        if a.size == len(co):
            me.attributes.new(k,"FLOAT","POINT").data.foreach_set("value", a.ravel())
    me.update(calc_edges=True)
    return me


def _object(col, key, data):
    ob = bpy.data.objects.new("FR place "+key, data)
    ob[KEY] = key
    col.objects.link(ob)
    return ob


def _plants(col, rows):
    """Reuse the rock instancer. One copy of a plant mesh per variant and season."""
    from . import maker_scatter as MS, mountain_pieces as MP
    from ..core import green_plan
    shapes = bpy.data.collections.new("FR place plant shapes")
    shapes[TAG] = True
    cache, sizes, indices = {}, [], []
    for row in rows:
        key = green_plan.shape_key(row)
        if key not in cache:
            i = len(cache)
            name = f"FR green {i:04d} {row['plant']}"
            buf = green_plan.shape(row)
            mesh = bpy.data.meshes.new(name)
            mesh[MS.SHAPE_KEY] = key
            MS._fill(mesh, buf, season=row["colours"])
            height = max((float(v[:,2].max()) for v in buf.v if len(v)), default=1.)
            shapes.objects.link(bpy.data.objects.new(name,mesh))
            cache[key] = i, max(height,.01)
            yield
        i,height = cache[key]
        sizes.append(row["size"][2]/height)
        indices.append(i)
    me = bpy.data.meshes.new("FR place green")
    me.vertices.add(len(rows))
    me.vertices.foreach_set("co",np.array([p["place"] for p in rows],np.float32).ravel())
    rotations = np.zeros((len(rows),3),np.float32)
    rotations[:,2] = [p["turn"] for p in rows]
    me.attributes.new("fr_turn","FLOAT_VECTOR","POINT").data.foreach_set("vector",rotations.ravel())
    me.attributes.new("fr_size","FLOAT","POINT").data.foreach_set("value",np.array(sizes,np.float32))
    me.attributes.new("fr_shape","INT","POINT").data.foreach_set("value",np.array(indices,np.int32))
    ob = _object(col,"Seasonal plants",me)
    mod = ob.modifiers.new("Plants","NODES")
    mod.node_group = MP._stone_group()
    MS.set_input(mod,"Shapes",shapes)


def draw(tmp, parent, d):
    from . import bridge_pieces, buildings, mountain_pieces as MP, maker_water, maker_falls
    from ..core.building_kinds import worship
    col = bpy.data.collections.new("FR Real place details")
    col[TAG] = True
    parent.children.link(col)
    waters = maker_water.objects(tmp)
    surfaces = {}
    for key in (*d.reaches,*d.canals):
        ob = waters.get(key)
        if ob:
            surfaces[key] = ob.active_material
            ob.hide_render = ob.hide_viewport = True
    for p in d.meshes:
        if not len(p.faces):
            continue
        reach = d.reaches.get(p.body)
        if reach and reach.drops and p.finishes == "water" and p.body in surfaces:
            # 0850 reads both scalar and vector point attributes, including
            # travel time, white water and the torn lower edge of a drop.
            ob = _object(col,p.name,bpy.data.meshes.new("FR place "+p.name))
            maker_falls._write(ob.data, reach.meshes["water"])
            maker_falls._look(ob, "water", waters[p.body])
            for key, batches in reach.points.items():
                for label, buf in batches.items():
                    if not len(buf["V"]):
                        continue
                    points = _object(col, f"{p.body}/{key}/{label}", bpy.data.meshes.new(label))
                    maker_falls._write(points.data,buf)
                    maker_falls._look(points,"mist" if label == "mist" else "drops",None)
        else:
            me = _mesh(p,surfaces.get(p.body))
            _object(col,p.name,me)
        yield
    for key, (pack, z, drawing) in d.houses.items():
        me = buildings.mesh("FR "+key,pack)
        if drawing is not None:
            worship.apply_glass(drawing,me,bpy.data.materials.new)
        ob = _object(col,key,me)
        ob.location.z = z
        yield
    for key, model in d.landmarks.items():
        for ob in draw_landmark(col,key,model):
            yield
    for plan in d.bridges:
        root = bridge_pieces.make(tmp,plan,detail="normal",collection=col)
        root[KEY] = plan.key
        for name, child in bridge_pieces.parts(root).items():
            child[KEY] = plan.key+"/"+name
        yield
    for i,xyz in enumerate(d.lights):
        data = bpy.data.lights.new("Tunnel lamp","POINT")
        data.energy = 65
        _object(col,f"Tunnel lamp {i}",data).location = xyz
    if d.rocks:
        kind, skin, stones = d.rocks
        for label, fn, part in (("Wall",MP.mesh,skin),("Stones",MP.stones,stones)):
            if part is None or not len(part.v if label == "Wall" else part):
                continue
            ob = fn(f"FR {label} {col.session_uid}",part,kind,tmp)
            tmp.collection.objects.unlink(ob)
            col.objects.link(ob)
            ob[KEY] = label
            yield
    if d.green:
        yield from _plants(col,d.green)


def collection(scene):
    from . import maker_terrain
    tc = maker_terrain.collection(scene)
    return next((c for c in tc.children if c.get(TAG)),None) if tc else None


def remove_unused(drop):
    drop([c for c in bpy.data.collections if c.get(TAG) and not c.users and not c.library])


def _objects(scene):
    col = collection(scene)
    result = {}
    if col:
        for ob in col.objects:
            if KEY in ob:
                result.setdefault(ob[KEY], ob)
    return result


def _pose(ob):
    return [round(v, 6) for row in ob.matrix_basis for v in row]


def _slots(ob):
    return [s.material.name if s.material else "" for s in ob.material_slots]


def replay(scene, tmp, made, square):
    """Carry the user's object edits to the next Make of this square.

    Compare against last Make at handover, after the last change check. Write
    only to the temporary objects. Keep edits for a temporarily disabled part.
    """
    from mathutils import Matrix
    from . import bridge_pieces

    old = made.get("detail_objects", {}) if square and square.to_data() == made.get("square") else {}
    edits = old.get("edits", {})
    previous = _objects(scene)
    for key, (pose, slots) in old.get("original", {}).items():
        ob = previous.get(key)
        if ob is None:
            edits[key] = {"deleted": True}
            continue
        change = {}
        if _pose(ob) != pose:
            change["pose"] = _pose(ob)
        chosen = {str(i): name for i, name in enumerate(_slots(ob))
                  if i < len(slots) and name and name != slots[i]}
        if chosen:
            change["slots"] = chosen
        if change:
            edits[key] = change
        else:
            edits.pop(key, None)
    current = _objects(tmp)
    original = {}
    remove = []
    for key, ob in current.items():
        change = edits.get(key, {})
        if change.get("deleted"):
            remove.append(ob)
            continue
        original[key] = [_pose(ob), _slots(ob)]
        if "pose" in change:
            a = change["pose"]
            ob.matrix_basis = Matrix([a[i:i+4] for i in range(0,16,4)])
        for slot, name in change.get("slots", {}).items():
            if int(slot) < len(ob.material_slots) and name in bpy.data.materials:
                ob.material_slots[int(slot)].material = bpy.data.materials[name]
    for ob in remove:
        if bridge_pieces.TAG in ob:
            for child in ob.children_recursive:
                original.pop(child.get(KEY), None)
            bridge_pieces.remove(tmp, ob)
        else:
            bpy.data.objects.remove(ob, do_unlink=True)
    return dict(original=original, edits=edits)


def landmark_material(key):
    """Metre-scale grain and slight variation between courses, also on the review stage."""
    from ..core.landmarks.pieces import LOOKS
    name = "FR landmark "+key
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    rgb, rough, metal = LOOKS[key]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*[(v/255.)**2.2 for v in bytes.fromhex(rgb)],1.)
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if rough > .35:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2 if not metal else 8
        noise.inputs["Detail"].default_value = 5
        nt.links.new(coord.outputs["Object"], noise.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        for stop, factor in zip(ramp.color_ramp.elements, (.38,1.52)):
            stop.color = (*(v*factor for v in mat.diffuse_color[:3]),1.)
        nt.links.new(noise.outputs["Fac"],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .035 if not metal else .001
        nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs[0],bs.inputs["Normal"])
    return mat


def draw_landmark(col, source, model):
    from .rail_works import fill
    materials = [landmark_material(k) for k in model.materials]
    for name,p in model.parts.items():
        key = f"landmark/{source}/{name}"
        me = bpy.data.meshes.new(key)
        for mat in materials:
            me.materials.append(mat)
        fill(me,p)
        yield _object(col,key,me)
