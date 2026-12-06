"""The surroundings, props and people ask the Fresing assets pack first (task 0362, study 0344 P9).

Everything here answers "code" (None) without a pack, in a project that does not use it, with the switch off, and on
any fault – then today's code builds exactly as before. Nothing here writes ``fr_prop_ver``, ``MAT_VERSION`` or a load
handler: a project keeps its look until "Use the new Fresing looks" (0359) changes it.

* **Materials by key.** A surroundings / prop / person material of the pack comes *inside* an environment, prop or
  person item (0344 2.3), keyed by its ``fr_env`` – the key today's code material has (``FR_env <key>``,
  ``FR_prop <key>``). ``keyed_material(scene, key, kinds, of=)`` finds such a material among the project's own
  copies; it never brings anything.
* **Props** (``prop:<KIND>``): ``prop_mesh`` = the pack object's mesh when it keeps the props' contract
  (``check_prop``: one mesh, FACE ``fr_lod`` 1 and 2, lowest point at z = 0, origin inside its footprint, sized in
  metres), else None and ONE log line per id and version.
* **People** (``person:<OUTFIT>``): ``person_figure`` = a figure on the rig contract (``check_person``: 17 bones with
  today's names and parents, a vertex group per bone, Basis + the 6 finger shape keys, 1.7835 m tall standing on
  z = 0); ``person_mesh`` = a copy of its mesh scaled to the person's height. No new looks (0303's picks).
* **Environments** (``environment:<KIND>``): ``environment`` = the pack's collection when it holds modules
  (objects with ``fr_module``); ``modules`` = {key: object}.

A brought item has no users (0355): the item itself gets a fake user here so the project keeps it (and saves it) –
placed props and people only use its mesh. ``register()`` tells 0355's update engine (``assets.register_kind``) how
an update and "Use the new Fresing looks" swap these kinds.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import assets_keep as K
from . import assets
from ..core import units_text as ut

MODULE_TAG = "fr_module"            # on a pack environment's object: the code module it replaces ("floor", "bench" …)
SRC = "fr_pack_src"                 # on a placed prop's / person's mesh made from a pack item: "<id>@<version>"
LOD = "fr_lod"
FLOOR_TOL = 1e-3                    # m: a prop's / module's lowest point at z = 0
SIZE_RATIO = (0.5, 2.0)             # a pack prop's largest size against its code twin's: metres, not mm or inches
HEIGHT_TOL = 0.02                   # a pack person's height against REST_HEIGHT
FEET_TOL = 0.01
BONE_TOL = 0.02                     # m: a pack figure's bone head / tail from the app's rest pose

_ONCE: set = set()                  # (id, version, why) logged this session
_KEYED: dict = {"sig": None, "map": {}}
_PREFER: dict = {}                  # full id -> the new copy, while 0355's update swaps it in (review finding 2)


def _scene(scene=None):
    return scene if scene is not None else getattr(bpy.context, "scene", None) or (
        bpy.data.scenes[0] if len(bpy.data.scenes) else None)


def _log(full_id: str, idb, why: str) -> None:
    ver = assets.stamp_of(idb).get("version", "") if idb is not None else ""
    if (full_id, ver, why) in _ONCE:
        return
    _ONCE.add((full_id, ver, why))
    print(f"Fresing Render (assets): {full_id} {ver} is not used – {why}; the built-in one is used")


def forget() -> None:
    _ONCE.clear()
    _KEYED["sig"], _KEYED["map"] = None, {}


def _keep(idb) -> None:
    """The project keeps the item: a brought copy has no users (0355) and would not be saved."""
    try:
        if not idb.use_fake_user:
            idb.use_fake_user = True
    except Exception:  # noqa: BLE001
        pass


def _ask(scene, full_id: str):
    if full_id in _PREFER:                  # a swap rebuilds from the NEW copy (the project's version is still old)
        return _PREFER[full_id]
    sc = _scene(scene)
    if sc is None:
        return None
    ans = assets.get(sc, full_id)
    return None if ans.source == "code" else ans.datablock


def is_pack(idb) -> bool:
    """A datablock that came from the pack (stamped by 0355), or a mesh this module made from one."""
    try:
        return bool(assets.stamp_of(idb)) or bool(idb.get(SRC))
    except Exception:  # noqa: BLE001
        return False


def item_id(idb) -> str:
    """The pack id of a brought item ("environment:FACTORY"), "" for anything else."""
    try:
        return str(assets.stamp_of(idb).get("id", ""))
    except Exception:  # noqa: BLE001
        return ""


def _src(idb) -> str:
    st = assets.stamp_of(idb)
    return f"{st.get('id', '')}@{st.get('version', '')}"


# ---------------------------------------------------------------------------
# materials by key
# ---------------------------------------------------------------------------

def _keyed_map() -> dict:
    """{(key, item id): [materials]} of every stamped pack material with an ``fr_env`` key (cached per file state)."""
    mats = bpy.data.materials
    n = len(mats)
    sig = (n, mats[0].as_pointer() if n else 0, mats[n - 1].as_pointer() if n else 0)
    if _KEYED["sig"] == sig:
        return _KEYED["map"]
    out: dict = {}
    for m in mats:
        if m.library is not None:
            continue
        key = m.get("fr_env")
        if not isinstance(key, str) or not key:
            continue
        st = assets.stamp_of(m)
        if st.get("id"):
            out.setdefault((key, st["id"]), []).append(m.name)
    _KEYED["sig"], _KEYED["map"] = sig, out
    return out


def keyed_material(scene, key: str, kinds=("prop", "person"), of: str = ""):
    """The pack material whose ``fr_env`` is ``key`` among the project's own copies of items of ``kinds`` (or of the
    one item ``of``), the project's pack version first; None = today's code material. Never raises."""
    try:
        found = []
        for (k, item), names in _keyed_map().items():
            if k != key or (of and item != of) or (not of and item.split(":", 1)[0] not in kinds):
                continue
            found += [bpy.data.materials.get(n) for n in names]
        found = [m for m in found if m is not None and m.get("fr_env") == key]
        if not found:
            return None
        sc = _scene(scene)
        i = K.best([assets.stamp_of(m) for m in found], assets.version(sc) if sc is not None else "")
        return found[i]
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (assets): material", key, "–", exc)
        return None


# ---------------------------------------------------------------------------
# props
# ---------------------------------------------------------------------------

def _coords(me) -> np.ndarray:
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def check_prop(ob, kind: str = "") -> list:
    """What breaks the props' contract (0344 2.3): [] = it may be placed."""
    if ob is None or getattr(ob, "type", "") != "MESH" or ob.data is None or not len(ob.data.vertices):
        return ["it is not one mesh"]
    bad = []
    me = ob.data
    att = me.attributes.get(LOD)
    vals = set()
    if att is not None and att.domain == "FACE" and att.data_type == "INT" and len(att.data):
        arr = np.zeros(len(att.data), np.int32)
        att.data.foreach_get("value", arr)
        vals = {int(v) for v in np.unique(arr)}
    if vals != {1, 2}:
        bad.append("its mesh needs both levels as the FACE attribute fr_lod (1 and 2)")
    co = _coords(me)
    lo, hi = co.min(axis=0), co.max(axis=0)
    if abs(float(lo[2])) > FLOOR_TOL:
        bad.append(f"its lowest point is at z = {ut.m(float(lo[2]), 4)}, not on the floor")
    if not (lo[0] <= 0.0 <= hi[0] and lo[1] <= 0.0 <= hi[1]):
        bad.append("its origin is not inside its footprint")
    if kind:
        try:
            from ..core import surroundings as S
            want = max(S.prop_size(kind))
            have = float(max(hi - lo))
            if not (SIZE_RATIO[0] * want <= have <= SIZE_RATIO[1] * want):
                bad.append(f"it is {ut.m(have, 3)} across where the {kind.lower()} is {ut.m(want, 2)} (not in metres?)")
        except Exception:  # noqa: BLE001 - an unknown kind: no size to compare
            pass
    return bad


def prop_object(scene, kind: str):
    """The pack's prop ``kind`` (the project's copy, or brought now) when it keeps the contract; else None."""
    full = f"prop:{kind}"
    try:
        ob = _ask(scene, full)
        if ob is None:
            return None
        bad = check_prop(ob, kind)
        if bad:
            _log(full, ob, "; ".join(bad))
            return None
        _keep(ob)
        return ob
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (assets): prop", kind, "–", exc)
        return None


def prop_mesh(scene, kind: str):
    """The mesh every placed prop ``kind`` shares (the pack item's own), or None: today's mesh."""
    ob = prop_object(scene, kind)
    if ob is None:
        return None
    me = ob.data
    if not me.get(SRC):
        me[SRC] = _src(ob)
    return me


# ---------------------------------------------------------------------------
# people (the rig contract only – 0303's looks are still open)
# ---------------------------------------------------------------------------

def _figure_parts(item):
    """(mesh object, armature object) of a pack person: an object (its armature = parent / modifier) or a
    collection holding both."""
    if isinstance(item, bpy.types.Collection):
        obs = list(item.all_objects)
    elif isinstance(item, bpy.types.Object):
        obs = [item] + ([item.parent] if item.parent is not None else []) + list(item.children)
    else:
        return None, None
    mesh = next((o for o in obs if o.type == "MESH"), None)
    arm = next((o for o in obs if o.type == "ARMATURE"), None)
    if arm is None and mesh is not None:
        arm = next((m.object for m in mesh.modifiers if m.type == "ARMATURE" and m.object is not None), None)
    return mesh, arm


def check_person(item) -> list:
    """What breaks the rig contract (0344 2.3; ``core/person_rig``): [] = the app may rig it."""
    from ..core import person_rig as rigc
    from ..core import props_detail as P
    from . import person_rig
    mesh, arm = _figure_parts(item)
    if mesh is None or mesh.data is None or not len(mesh.data.vertices):
        return ["it holds no mesh"]
    bad = []
    if arm is None:
        bad.append("it holds no armature")
    else:
        bones = {b.name: (b.parent.name if b.parent else "") for b in arm.data.bones}
        if set(bones) != set(rigc.BONES):
            miss = sorted(set(rigc.BONES) - set(bones))
            extra = sorted(set(bones) - set(rigc.BONES))
            bad.append("its bones are not the app's " + str(len(rigc.BONES))
                       + (f" (missing {', '.join(miss)})" if miss else "") + (f" (extra {', '.join(extra)})" if extra
                                                                             else ""))
        else:
            wrong = [b for b in rigc.BONES if bones[b] != (rigc.PARENT[b] or "")]
            if wrong:
                bad.append(f"bones with another parent: {', '.join(wrong)}")
            # the app drives the figure with ITS rig at its rest pose: the figure's bones must stand there (review 5)
            fig = rigc.Figure(P.REST_HEIGHT)
            to_mesh = np.array(mesh.matrix_world.inverted() @ arm.matrix_world)
            off = []
            for b in rigc.BONES:
                head, B, ln = fig.rest_matrix(b)
                bone = arm.data.bones[b]
                for got, want in ((bone.head_local, np.asarray(head, float)),
                                  (bone.tail_local, np.asarray(head, float) + np.asarray(B)[:, 1] * ln)):
                    g = to_mesh[:3, :3] @ np.array(got[:]) + to_mesh[:3, 3]
                    if float(np.linalg.norm(g - want)) > BONE_TOL:
                        off.append(b)
                        break
            if off:
                bad.append(f"bones not in the app's rest pose (more than {ut.mm(BONE_TOL)} off): "
                           f"{', '.join(off)}")
    groups = {g.name for g in mesh.vertex_groups}
    if not set(rigc.BONES) <= groups:
        bad.append(f"no vertex group for {', '.join(sorted(set(rigc.BONES) - groups))}")
    keys = mesh.data.shape_keys
    names = {k.name for k in keys.key_blocks} if keys is not None else set()
    if keys is None or not set(person_rig.FINGER_KEYS) <= names:
        bad.append(f"it needs the shape keys {', '.join(person_rig.FINGER_KEYS)}")
    co = _coords(mesh.data)
    if abs(float(co[:, 2].min())) > FEET_TOL:
        bad.append(f"its feet are at z = {ut.m(float(co[:, 2].min()), 3)}, not on the floor")
    top = float(co[:, 2].max())
    if abs(top - P.REST_HEIGHT) > HEIGHT_TOL * P.REST_HEIGHT:
        bad.append(f"it is {ut.m(top, 3)} tall, not {ut.m(P.REST_HEIGHT, 2)}")
    return bad


def person_figure(scene, outfit: str):
    """The pack's mesh object for a person in ``outfit`` when its figure keeps the rig contract; else None."""
    full = f"person:{outfit}"
    try:
        item = _ask(scene, full)
        if item is None:
            return None
        bad = check_person(item)
        if bad:
            _log(full, item, "; ".join(bad))
            return None
        _keep(item)
        mesh, _arm = _figure_parts(item)
        src = _src(item)
        if mesh.get(SRC) != src:                    # (a copy of an older figure carries the older one's)
            mesh[SRC] = src
        return mesh
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (assets): person", outfit, "–", exc)
        return None


def person_mesh(figure, name: str, height: float):
    """A copy of the pack figure's mesh, scaled from REST_HEIGHT to ``height`` (its shape keys too; vertex groups and
    weights come along with the mesh)."""
    from mathutils import Matrix

    from ..core import props_detail as P
    me = figure.data.copy()
    me.name = name
    if assets.STAMP in me:                  # a person's own scaled copy is not a pack datablock (review finding 3)
        del me[assets.STAMP]
    me.transform(Matrix.Scale(float(height) / P.REST_HEIGHT, 4), shape_keys=True)
    me[SRC] = figure.get(SRC) or _src(figure)
    return me


# ---------------------------------------------------------------------------
# environments
# ---------------------------------------------------------------------------

def environment(scene, kind: str):
    """The pack's environment ``kind`` (a collection of modules), or None: today's layout."""
    full = f"environment:{kind}"
    try:
        col = _ask(scene, full)
        if col is None:
            return None
        if not isinstance(col, bpy.types.Collection) or not modules(col):
            _log(full, col, "it holds no modules (objects with fr_module)")
            return None
        _keep(col)
        return col
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (assets): environment", kind, "–", exc)
        return None


def modules(col) -> dict:
    """{module key: mesh object} of a pack environment; a module that breaks the contract (a mesh lying on z = 0,
    origin inside its footprint) is left out with one log line."""
    out = {}
    for ob in col.all_objects:
        key = ob.get(MODULE_TAG)
        if not isinstance(key, str) or not key or ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
            continue
        co = _coords(ob.data)
        lo, hi = co.min(axis=0), co.max(axis=0)
        if not (lo[0] <= 0.0 <= hi[0] and lo[1] <= 0.0 <= hi[1]) or hi[2] < -FLOOR_TOL:
            _log(_src(col).split("@")[0], col, f"its module {key!r} is not centred on its origin")
            continue
        out.setdefault(key, ob)
    return out


# ---------------------------------------------------------------------------
# 0355's update engine: how these kinds are swapped
# ---------------------------------------------------------------------------

def _swap_prop(old, new) -> bool:
    """A newer pack prop: every placed prop showing the old mesh takes the new one (where it stands)."""
    forget()
    if old.data is not None and new.data is not None and old.data != new.data:
        new.data[SRC] = _src(new)
        old.data.user_remap(new.data)
    _keep(new)
    old.use_fake_user = False
    return False


def _swap_person(old, new) -> bool:
    """A newer pack person: every rigged person made from the old figure is made again from the new one."""
    from . import person_rig, props_scale
    _keep(new)
    old.use_fake_user = False
    forget()
    was = {_src(old)}
    _PREFER[item_id(new)] = new
    try:
        for ob in [o for o in bpy.data.objects if props_scale.is_person(o) and o.data is not None
                   and o.data.get(SRC) in was]:
            try:
                person_rig.ensure(ob, rebuild=True)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render (assets): person", ob.name, "–", exc)
    finally:
        _PREFER.clear()
    return False


def _swap_environment(old, new) -> bool:
    """A newer pack environment: its modules come in again in the code layout (the surroundings built again)."""
    _keep(new)
    old.use_fake_user = False
    old.user_remap(new)
    forget()
    from . import surroundings
    root = surroundings.root_object()
    if root is None or root.get("fr_env_pack") != item_id(new):
        return False
    sc = _scene(None)
    _PREFER[item_id(new)] = new
    try:
        root["fr_key"] = ""                             # stale: built again with the new modules
        surroundings.ensure(sc, sc.fresing)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (assets): surroundings –", exc)
    finally:
        _PREFER.clear()
    return False


def _code_props(scene, reg) -> list:
    """(kind, placed props) of the code props whose kind the pack has."""
    from . import surroundings
    by: dict = {}
    for ob in surroundings.props(scene):
        kind = ob.get(surroundings.PROP_TAG)
        if kind == "PERSON" or ob.data is None or is_pack(ob.data) or not reg.has(f"prop:{kind}"):
            continue
        by.setdefault(kind, []).append(ob)
    return sorted(by.items())


def _prop_changes(scene, reg) -> list:
    from ..core import surroundings as S
    return [K.Change(f"prop:{kind}", "prop", "code", "", reg.version, S.PROPS[kind][0])
            for kind, _obs in _code_props(scene, reg)]


def _prop_apply(scene, reg) -> list:
    from . import props_scale
    todo = _code_props(scene, reg)
    if not todo:
        return []
    assets._set_source(K.PACK, reg.version)
    done = []
    for kind, obs in todo:
        for ob in obs:
            props_scale.rebuild(ob)
        if all(is_pack(ob.data) for ob in obs):
            done.append(f"prop:{kind}")
    return done


def _code_people(scene, reg) -> list:
    from . import people
    return [ob for ob in people.people(scene) if ob.data is not None and not is_pack(ob.data)
            and reg.has(f"person:{ob.fresing_person.outfit}") and people.person_rig.rig_of(ob) is not None]


def _person_changes(scene, reg) -> list:
    return [K.Change(f"person:{ob.fresing_person.outfit}", "person", "code", "", reg.version, ob.name)
            for ob in _code_people(scene, reg)]


def _person_apply(scene, reg) -> list:
    from . import person_rig
    todo = _code_people(scene, reg)
    if not todo:
        return []
    assets._set_source(K.PACK, reg.version)
    done = []
    for ob in todo:
        person_rig.ensure(ob, rebuild=True)
        if is_pack(ob.data):
            done.append(f"person:{ob.fresing_person.outfit}")
    return list(dict.fromkeys(done))


def _env_kind(scene) -> str:
    from . import surroundings
    root = surroundings.root_object()
    kind = root.get("fr_kind") if root is not None else ""
    return kind if isinstance(kind, str) else ""


def _env_changes(scene, reg) -> list:
    from . import surroundings
    kind = _env_kind(scene)
    root = surroundings.root_object()
    if not kind or not reg.has(f"environment:{kind}") or (root is not None and root.get("fr_env_pack")):
        return []
    from ..core import surroundings as S
    return [K.Change(f"environment:{kind}", "environment", "code", "", reg.version, S.KIND[kind].label)]


def _env_apply(scene, reg) -> list:
    from . import surroundings
    todo = _env_changes(scene, reg)
    if not todo:
        return []
    assets._set_source(K.PACK, reg.version)
    surroundings.ensure(scene, scene.fresing, replace=True)
    root = surroundings.root_object()
    return [c.id for c in todo] if root is not None and root.get("fr_env_pack") else []


_KINDS = {"prop": dict(swap=_swap_prop, code_changes=_prop_changes, code_apply=_prop_apply),
          "person": dict(swap=_swap_person, code_changes=_person_changes, code_apply=_person_apply),
          "environment": dict(swap=_swap_environment, code_changes=_env_changes, code_apply=_env_apply)}


def register() -> None:
    for kind, hooks in _KINDS.items():
        assets.register_kind(kind, **hooks)


def unregister() -> None:
    for kind, hooks in _KINDS.items():
        h = assets.HOOKS.get(kind)
        if h is not None and h.swap is hooks["swap"]:
            assets.unregister_kind(kind)
    forget()
