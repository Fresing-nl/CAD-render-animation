"""Task 0760: a STEP part of several bodies split into parts of its own – no Blender.

A supplier often sends a whole machine as ONE part of many bodies (solids). The STEP reader records, for every unique
part of several bodies, which body each meshed CAD face is on (``b<mesh>`` in meshes.npz, one number per face in the
order of ``f<mesh>``) and the bodies' names from the file (``meshes[mid]["bodies"]``: a name or '' per body; the loose
surfaces, when there are any, are the last one).

``split`` turns the chosen part nodes of a stored import into sub-assemblies of the same name, ID and place, with one
part per body – the build (``blender/build.prepare``) does it, so an import, a model update and the right-click Split
into its bodies / One part again (a model update on the same stored import) all make the same objects:

* a body's name is its own from the file when it has one, else "<part> body 1", "<part> body 2" … biggest first – such
  a name, and a file's name several bodies share (four bolts "ISO 4017 - M10 x 30"), is marked as made
  (``made_name``), so a model update pairs those bodies by their shape and place, never by the number or the name
  (``blender/reimport.match``: a body added or removed shifts the numbers); a body with a name of its own pairs by it;
* the loose surfaces (faces outside every solid) stay together as one part "<part> surfaces";
* more than ``LIMIT`` bodies: the ``LIMIT`` biggest are parts, the rest together one part "<part> small pieces";
* every copy of a part splits the same way (the choice is per part name: ``wanted``);
* a body's mesh is cut from the part's (its faces' triangles and points, normals, face colours, CAD faces, round faces
  for joints), in the part's own coordinates: the body sits where it sat in the part. Its mesh key is the part's plus
  the body (a model update takes an unchanged body's mesh), and ``faces`` lists the part's CAD faces it took (what was
  painted on face 7 of the part is on the body's face ``faces.index(7)``).
"""

from __future__ import annotations

import numpy as np

LIMIT = 1000                  # bodies kept apart at most; the smallest after that go together ("… small pieces")
SURFACES = "surfaces"
SMALL = "small pieces"


def bodies_of(meta: dict) -> int:
    """How many parts a split of this mesh makes (0: one body, nothing to split)."""
    b = meta.get("bodies") if isinstance(meta, dict) else None
    return len(b) if isinstance(b, list) and len(b) >= 2 else 0


def wanted(name: str, split_all: bool, by_name: dict | None) -> bool:
    """Is a part of this name split? ``by_name`` ({part name: True / False}, the right-click choices) wins over
    ``split_all`` (the import's tick)."""
    if by_name and name in by_name:
        return bool(by_name[name])
    return bool(split_all)


def count(info: dict) -> tuple:
    """(placed parts that have several bodies, the parts a split of all of them makes, the most bodies one part has)."""
    metas = info.get("meshes") or []
    parts = made = most = 0
    for n in info.get("nodes") or []:
        if n.get("kind") != "part" or not (0 <= n.get("mesh", -1) < len(metas)):
            continue
        k = bodies_of(metas[n["mesh"]])
        if k:
            parts += 1
            made += min(k, LIMIT + 1)
            most = max(most, k)
    return parts, made, most


def count_scan(scan: dict) -> tuple:
    """The same as ``count`` from the quick scan of a file before it is read (``importer/step_meta.scan``)."""
    parts = made = most = 0
    for p in scan.get("parts") or []:
        k = int(p.get("bodies") or 0)
        if k < 2:
            continue
        n = int(p.get("copies") or p.get("count") or 1)
        parts += n
        made += n * min(k, LIMIT + 1)
        most = max(most, k)
    return parts, made, most


def line(parts: int, made: int, most: int, on: bool) -> str:
    """The line under the import's tick: what the file has, what the tick does – as long on as off."""
    from .words import plural
    if not parts:
        return "No part of this file has several bodies: every part stays as it is"
    has = f"{plural(parts, 'part')} of several bodies ({made} bodies in all)"
    if most > LIMIT:
        return (f"{has}; one has {most:,} bodies: {'its' if on else 'split, its'} {LIMIT:,} biggest become parts, the "
                f"rest one part \"… {SMALL}\"")
    if on:
        return f"{has}: each becomes a sub-assembly with a part per body"
    return f"{has}: off, each stays one part (right-click one to split it later)"


class Arrays:
    """The cache's arrays with the bodies' meshes on top (``split``'s new mesh numbers); reads like the npz."""

    def __init__(self, base, extra: dict):
        self.base, self.extra = base, extra
        self.files = list(getattr(base, "files", base)) + list(extra)

    def __contains__(self, key) -> bool:
        return key in self.extra or key in self.base

    def __getitem__(self, key):
        if key in self.extra:
            return self.extra[key]
        return self.base[key]


def _cut(arrays, mid: int, meta: dict, groups: list, key: str) -> tuple:
    """The mesh of the faces whose body is in ``groups``: (arrays, meta) – None when it has no triangle."""
    b = np.asarray(arrays[f"b{mid}"])
    starts = np.asarray(arrays[f"f{mid}"], dtype=np.int64)
    faces = np.nonzero(np.isin(b, groups))[0]
    if not len(faces):
        return None
    counts = starts[faces + 1] - starts[faces]
    keep = faces[counts > 0]
    counts = starts[keep + 1] - starts[keep]
    if not len(keep):
        return None
    tri_idx = np.concatenate([np.arange(starts[f], starts[f + 1]) for f in keep])
    tri = np.asarray(arrays[f"t{mid}"])[tri_idx]
    used, inv = np.unique(tri.ravel(), return_inverse=True)
    pos = np.asarray(arrays[f"p{mid}"])[used]
    out = {"p": pos.astype(np.float32), "n": np.asarray(arrays[f"n{mid}"])[used].astype(np.float32),
           "t": inv.reshape(-1, 3).astype(np.int32)}
    new_starts = np.concatenate([[0], np.cumsum(counts)]).astype(np.int32)
    out["f"] = new_starts
    palette = list(meta.get("palette") or [])
    if palette and f"c{mid}" in arrays:
        out["c"] = np.asarray(arrays[f"c{mid}"])[tri_idx].astype(np.int16)
    # round faces (joints): each face's (start, count, axis) moves with its face; axes numbered again
    old_face = {int(starts[f]): j for j, f in enumerate(keep)}
    af = list(meta.get("axis_faces") or [])
    radii = list(meta.get("axis_radii") or [])
    axes = list(meta.get("axes") or [])
    new_af, new_radii, new_axes, ax_map = [], [], [], {}
    for t in range(len(af) // 3):
        start, n_tris, ax = int(af[3 * t]), int(af[3 * t + 1]), int(af[3 * t + 2])
        j = old_face.get(start)
        if j is None or not (0 <= ax < len(axes)):
            continue
        if ax not in ax_map:
            ax_map[ax] = len(new_axes)
            new_axes.append(list(axes[ax]))
        new_af.extend((int(new_starts[j]), n_tris, ax_map[ax]))
        if t < len(radii):
            new_radii.append(radii[t])
    if len(new_radii) != len(new_af) // 3:
        new_radii = []
    m = {"name": "", "tris": int(len(out["t"])), "palette": palette if "c" in out else [],
         "bbox": [pos.min(axis=0).tolist(), pos.max(axis=0).tolist()],
         "axes": new_axes, "axis_faces": new_af, "axis_radii": new_radii, "faces": [int(f) for f in keep]}
    if meta.get("palette_names") and "c" in out:
        m["palette_names"] = list(meta["palette_names"])
    if key:
        m["key"] = key
    return out, m


def _size(arr: dict) -> float:
    p = arr["p"]
    ext = p.max(axis=0) - p.min(axis=0)
    return float(max(ext[0], 1e-6) * max(ext[1], 1e-6) * max(ext[2], 1e-6))


def _area_colour(arr: dict, n: int) -> int:
    """The palette entry most of this mesh's surface has (-1: none)."""
    if "c" not in arr or not n:
        return -1
    p, t, c = arr["p"], arr["t"], arr["c"]
    a = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1)
    keep = c >= 0
    if not keep.any():
        return -1
    return int(np.bincount(c[keep], weights=a[keep], minlength=n).argmax())


def plan_mesh(arrays, mid: int, meta: dict, part_name: str, limit: int = LIMIT) -> list:
    """The bodies of mesh ``mid``, biggest first: [{"name", "made", "arrays", "meta", "group"}] – the loose surfaces and
    the small pieces (past ``limit``) last. [] when it cannot be cut (no body numbers, faces that do not add up)."""
    names = list(meta.get("bodies") or [])
    try:
        b = np.asarray(arrays[f"b{mid}"])
        starts = np.asarray(arrays[f"f{mid}"])
    except (KeyError, ValueError):
        return []
    if len(names) < 2 or len(b) != len(starts) - 1 or not len(b) or int(b.min()) < 0 or int(b.max()) >= len(names):
        return []
    loose = _loose_index(meta)
    if not (0 <= loose < len(names)):
        loose = -1
    key = meta.get("key") or ""
    solids = []
    for g in sorted(set(int(v) for v in b)):
        if g == loose:
            continue
        got = _cut(arrays, mid, meta, [g], f"{key}#body{g}" if key else "")
        if got is not None:
            solids.append((g, got))
    solids.sort(key=lambda t: (-_size(t[1][0]), -t[1][1]["tris"], t[0]))
    small = []
    if len(solids) > limit:
        small = [g for g, _got in solids[limit:]]
        solids = solids[:limit]
    file_names = [names[g].strip() for g, _got in solids]
    seen: dict = {}
    for nm in file_names:
        if nm:
            seen[nm.lower()] = seen.get(nm.lower(), 0) + 1
    out = []
    k = 0
    for (g, (arr, m)), nm in zip(solids, file_names):
        own = bool(nm) and seen.get(nm.lower()) == 1
        if not nm:
            k += 1
        # a name the file gives several bodies (four bolts "ISO 4017 - M10 x 30") is kept – it says what they are, and
        # the bolts are sorted as bolts –, but it is no name of one: such bodies pair by shape and place, as made ones
        name = nm if nm else f"{part_name} body {k}"
        m["name"] = name
        out.append({"name": name, "made": not own, "arrays": arr, "meta": m, "groups": [g]})
    if small:
        got = _cut(arrays, mid, meta, small, f"{key}#small" if key else "")
        if got is not None:
            got[1]["name"] = f"{part_name} {SMALL}"
            out.append({"name": got[1]["name"], "made": True, "arrays": got[0], "meta": got[1], "groups": small,
                        "small": len(small)})
    if loose >= 0:
        got = _cut(arrays, mid, meta, [loose], f"{key}#surfaces" if key else "")
        if got is not None:
            got[1]["name"] = f"{part_name} {SURFACES}"
            out.append({"name": got[1]["name"], "made": True, "arrays": got[0], "meta": got[1], "groups": [loose],
                        "surfaces": True})
    return out if len(out) >= 2 else []


def _loose_index(meta: dict) -> int:
    """The body number of the loose surfaces (-1: none): the reader numbers the solids first and the surfaces last,
    and says so in ``loose``."""
    v = meta.get("loose")
    return v if isinstance(v, int) and not isinstance(v, bool) else -1


def split(nodes: list, metas: list, arrays, split_all: bool = False, by_name: dict | None = None,
          limit: int = LIMIT) -> tuple:
    """(nodes, metas, arrays) with the chosen parts split into their bodies (see the module's text). Untouched input
    comes back as it is (the same objects) when nothing is split. Mesh numbers of the bodies follow the cache's."""
    want = [i for i, n in enumerate(nodes) if n.get("kind") == "part" and 0 <= n.get("mesh", -1) < len(metas)
            and bodies_of(metas[n["mesh"]]) and wanted(n.get("name", ""), split_all, by_name)]
    if not want:
        return nodes, metas, arrays
    metas = list(metas)
    extra: dict = {}
    planned: dict = {}                       # mesh -> (its bodies, their new mesh numbers)
    for i in want:
        mid = nodes[i]["mesh"]
        if mid in planned:
            continue
        bodies = plan_mesh(arrays, mid, metas[mid], metas[mid].get("name") or nodes[i].get("name") or "Part", limit)
        mids = []
        for body in bodies:
            nm = len(metas)
            body["meta"]["body_of"] = mid
            metas.append(body["meta"])
            for k, v in body["arrays"].items():
                extra[f"{k}{nm}"] = v
            mids.append(nm)
        planned[mid] = (bodies, mids)
    chosen = {i for i in want if planned[nodes[i]["mesh"]][0]}
    if not chosen:
        return nodes, metas, arrays
    out: list = []
    index: dict = {}
    for i, n in enumerate(nodes):
        m = dict(n)
        if n["parent"] >= 0:
            m["parent"] = index[n["parent"]]
        index[i] = len(out)
        out.append(m)
        if i not in chosen:
            continue
        mid = n["mesh"]
        bodies, mids = planned[mid]
        pal = list(metas[mid].get("palette") or [])
        whole = _area_colour({"p": arrays[f"p{mid}"], "t": arrays[f"t{mid}"], "c": arrays[f"c{mid}"]}, len(pal)) \
            if pal and f"c{mid}" in arrays else -1
        own_colour = n.get("color")
        from_faces = own_colour is not None and whole >= 0 and list(own_colour) == list(pal[whole])
        m.update(kind="assembly", mesh=-1, split=len(bodies), split_mesh=mid)
        me = index[i]
        counts: dict = {}
        for body, nm in zip(bodies, mids):
            c = counts[body["name"]] = counts.get(body["name"], 0) + 1
            colour = own_colour
            if from_faces:                    # the part's colour came from its bodies: each body its own
                ci = _area_colour(body["arrays"], len(pal))
                if ci >= 0:
                    colour = list(pal[ci])
            child = {"uid": f"{n['uid']}/{body['name']}#{c}", "name": body["name"], "instance": "", "parent": me,
                     "matrix": None, "kind": "part", "mesh": nm, "color": colour, "body": len(out) - me}
            for k in ("material", "material_name", "appearance"):
                if n.get(k):
                    child[k] = n[k]
            if body["made"]:
                child["made_name"] = True
            out.append(child)
    return out, metas, Arrays(arrays, extra)


def signatures(info: dict) -> dict:
    """{part name: (how many bodies, the bodies' own names sorted)} of the parts of several bodies in a stored import's
    tree (``tree.json``): what a part is, whatever the supplier calls it."""
    meshes = info.get("meshes") or []
    out: dict = {}
    for n in info.get("nodes") or []:
        mid = n.get("mesh", -1)
        if n.get("kind") != "part" or not isinstance(mid, int) or not (0 <= mid < len(meshes)):
            continue
        b = meshes[mid].get("bodies") if isinstance(meshes[mid], dict) else None
        if isinstance(b, list) and len(b) >= 2:
            out[n.get("name", "")] = (len(b), tuple(sorted(str(x) for x in b if x)))
    return out


def follow_renames(names: dict, old_info: dict | None, new_info: dict | None) -> dict:
    """The right-click choices ``names`` ({part name: split?}) for a new revision: a part the supplier renamed – its
    name gone, ONE new name with the same bodies (count and own names) – keeps its choice under the new name."""
    if not names or not old_info or not new_info:
        return dict(names or {})
    old_s, new_s = signatures(old_info), signatures(new_info)
    out = dict(names)
    for name, on in names.items():
        if name in new_s or name not in old_s:
            continue
        cands = [n for n, sig in new_s.items() if n not in old_s and n not in names and sig == old_s[name]]
        if len(cands) == 1:
            out[cands[0]] = on
    return out

