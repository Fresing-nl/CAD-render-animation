"""The small things outside a workshop in the scene (task 0860c): the colours of ``core/workshop_wall_fittings.py``'s part and its
lamps. Hand-over note: ``tasks/0860/SMALL-API.md``.

- ``look`` – ``maker_workshop.LOOKS``: ``"small RAL 1023"`` = 0621's powder paint in that colour and in the workshop's weather,
  ``"small logo"`` = the picture put on with ``sign_picture``.
- ``after`` – ``maker_workshop.AFTER``: per building ONE mesh object holds its lamps (task 0836a: glass, glow, a real light
  each; at most 72), on from dusk or by the building's switch. A lamp that only moves is moved in place: while a door is
  dragged no object is made (1.5 s each time at 25,000 parts).
- Nothing runs per frame. The lamps are derived: made again from the workshop's settings.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import lamps as LC
from ..core import workshop as W
from ..core import workshop_looks as WL
from ..core import workshop_wall_fittings as S

TAG = "fr_ws_small"                 # a carrier of lamps: its building's part name
LOGO = "FR workshop sign"           # the material with the sign's picture
LEVELS = {"dusk": LC.DUSK, "on": LC.ON, "off": LC.OFF}
FUNCTIONS = ("work", "deck")
NEAR = 12                           # up to so many lamps are drawn with bowl, bulb and glass


# ----------------------------------------------------------------------------------------------------------------------
# colours
# ----------------------------------------------------------------------------------------------------------------------

def look(kind: str, choice: str):
    from . import maker_looks as ML
    head, rest = WL.parse(choice)
    if head != S.KEY:
        return None
    if rest == "logo":
        m = bpy.data.materials.get(LOGO)
        if m is not None:
            return m
        rest = "RAL 9016"
    lk = WL.FIXED["handrail"]                                # 0621's powder paint; the colour is ours
    c = WL.colour_of(rest, lk) or WL.colour_of("", lk)
    return ML.material(WL.Resolved(kind, lk, c, WL._key(lk, c)), ML._weather_now())


def sign_picture(path: str) -> float:
    """Load a picture (a brand kit's logo: ``core/brand.logo_path``) for the sign boards, packed into the project. Returns
    its width / height: ``core/workshop_wall_fittings.put(ws, sign={"logo": that})`` shows it."""
    img = bpy.data.images.load(path, check_existing=False)
    img.pack()
    m = bpy.data.materials.get(LOGO) or bpy.data.materials.new(LOGO)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex, mix = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMix")
    tex.image, tex.extension = img, "EXTEND"
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.86, 0.87, 0.86, 1.0)    # the white board under a see-through logo
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4
    nt.links.new(b.outputs[0], out.inputs[0])
    w, h = img.size
    return w / h if w and h else 1.0


def restyle(scene, ws) -> None:
    """After a change of the weather: the painted faces in the new one (no mesh is made again)."""
    from . import maker_workshop as MW
    for name, ob in MW.objects(scene).items():
        if not name.startswith("small ") or ob.data is None:
            continue
        me = ob.data
        used = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", used)
        part = W.parts(ws, only=[name]).get(name)
        if part is None or len(part.N) != len(used):
            continue
        first = {}
        for i, m in zip(used.tolist(), part.M):
            first.setdefault(i, m)
        for i, m in first.items():
            got = look("hardware", m)
            if got is not None and me.materials[i] is not got:
                me.materials[i] = got


# ----------------------------------------------------------------------------------------------------------------------
# lamps
# ----------------------------------------------------------------------------------------------------------------------

def carriers(scene) -> dict:
    from . import maker_workshop as MW
    col = MW.collection(scene, make=False)
    return {ob[TAG]: ob for ob in (col.objects if col is not None else ()) if TAG in ob}


def web_objects(scene) -> list:
    """The lamps for the 3D page (the workshop's part itself is ``maker_workshop``'s)."""
    return list(carriers(scene).values())


WEB_PARTS = web_objects


def _lamps(rows, mid) -> list:
    return [LC.Lamp(f"small{i}", kind, tuple(a - b for a, b in zip(at, mid)), tuple(aim), w, h, round=False)
            for i, (kind, at, aim, w, h) in enumerate(rows[:72])]


def _drop(scene, ob) -> None:
    from . import lamps as BL
    for o in reversed(BL._family(ob)):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.lights).remove(data)


def _same_but_place(a: list, b: list) -> bool:
    from dataclasses import replace
    return len(a) == len(b) and all(replace(p, at=q.at) == q for p, q in zip(a, b))


def _shift(me, delta) -> None:
    """Every lamp's points of a mesh moved by its own ``delta`` (one row per lamp)."""
    n = len(me.polygons)
    row = np.empty(n * 3, np.float32)
    me.attributes["fr_lamp_i"].data.foreach_get("vector", row)
    lamp = np.rint(row.reshape(-1, 3)[:, 0]).astype(int)
    total, corner = np.empty(n, np.int32), np.empty(len(me.loops), np.int32)
    me.polygons.foreach_get("loop_total", total)
    me.loops.foreach_get("vertex_index", corner)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    of = np.zeros(len(me.vertices), int)
    of[corner] = np.repeat(lamp, total)
    me.vertices.foreach_set("co", (co.reshape(-1, 3) + delta[of]).astype(np.float32).ravel())
    at = me.attributes["fr_lamp_o"].data
    o = np.empty(n * 3, np.float32)
    at.foreach_get("vector", o)
    at.foreach_set("vector", (o.reshape(-1, 3) + delta[lamp]).astype(np.float32).ravel())
    me.update()


def _move(ob, old: list, new: list) -> None:
    from . import lamps as BL
    delta = np.asarray([[b - a for a, b in zip(p.at, q.at)] for p, q in zip(old, new)], float)
    if np.abs(delta).max() < 1e-6:
        return
    done = set()
    for o in BL._family(ob):
        if o.type == "LIGHT":
            i = list(o[BL.LIGHT])[0]
            o.location = [c + d for c, d in zip(o.location, delta[i])]
        elif o.type == "MESH" and o.data.name not in done:
            done.add(o.data.name)
            _shift(o.data, delta)
            if o.data.get(BL.LAMPS):
                BL._store(o.data, new)


def after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``: each building's lamps as its part has them now."""
    from . import lamps as BL
    from . import maker_workshop as MW
    have = carriers(scene)
    want, switch, T = {}, {}, None
    if ws is not None and MW.detail(scene) == "full":
        if not have and not any(n.startswith("small ") for n in names):
            return
        T = W._Topo(ws)
        want, switch = S.lamps(ws, T), S.switches(ws, T)
    for name in set(have) - set(want):
        _drop(scene, have.pop(name))
    made = False
    for name, rows in want.items():
        mid = S.middle(T, name)
        new, ob = _lamps(rows, mid), have.get(name)
        if ob is not None:
            old = BL.lamps_of(ob)
            if _same_but_place(old, new):
                if tuple(ob.location) != tuple(np.float32(c) for c in mid):
                    ob.location = mid
                _move(ob, old, new)
            else:
                _drop(scene, ob)
                ob = None
        if ob is None:
            ob = bpy.data.objects.new(f"FR {name} lamps", BL.mesh_of(f"FR {name} lamps", new,
                                                                     "near" if len(new) <= NEAR else "light"))
            ob[TAG] = name
            ob.location = mid
            ob.hide_select = True
            MW.collection(scene).objects.link(ob)
            BL.add(scene, ob, "OFF", lights=False)
            made = True
        level = LEVELS[switch.get(name, "dusk")]
        for fn in FUNCTIONS:
            if any(p.fn == fn for p in new) and ob.get(LC.prop(fn)) != level:
                BL.set_function(ob, fn, level)
        have[name] = ob
    if made:
        BL.refresh(scene)
    from . import close_up, condition
    from ..core import condition as CO
    for name, host in MW.objects(scene).items():
        if not name.startswith("small "):
            continue
        if CO.START not in host:
            condition.begins(host)
        condition.dress(scene, [host])
        carrier = have.get(name)
        if carrier is None:
            continue
        # The close housing is an instance on the fittings, with the carrier's switches.
        for fn in FUNCTIONS:
            prop = LC.prop(fn)
            level = carrier.get(prop, LC.OFF)
            if host.get(prop) != level:
                host[prop] = level
        me = carrier.data
        if close_up.PIECE not in me.attributes:
            row = np.empty(3 * len(me.polygons), np.float32)
            me.attributes["fr_lamp_i"].data.foreach_get("vector", row)
            pieces = me.attributes.new(close_up.PIECE, "INT", "FACE")
            pieces.data.foreach_set("value", row[::3].astype(np.int32) + 1)


def hook() -> None:
    from . import maker_workshop as MW
    if look not in MW.LOOKS:
        MW.LOOKS.append(look)
    if after not in MW.AFTER:
        MW.AFTER.append(after)


def unhook() -> None:
    from . import maker_workshop as MW
    for lst, fn in ((MW.LOOKS, look), (MW.AFTER, after)):
        while fn in lst:
            lst.remove(fn)
