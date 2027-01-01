"""Task 0855c: do the grey CAD colours of a model mean bare metal? Measures; changes nothing.

    blender -b --app-template fresing_render --python-exit-code 1 --python grey_check.py -- --file <project.blend or
        model.step> --out <numbers.txt>

The owner starts it with ``tasks/0855/Grey check.bat`` (zipped with this file in ``tasks/0855/GreyCheck.zip``). The text
file holds numbers and the fixed words below only: **no name of a part, a group, a material, a file, a folder or a
person**. Anything read from the model is turned into one of those words here, never copied.
"""
from __future__ import annotations

import collections
import importlib
import os
import re
import shutil
import sys
import tempfile
import traceback

SPREAD = 14                        # neutral grey: the largest and smallest of R, G, B differ by at most this (of 255)
NEARLY = 30                        # "nearly grey": up to this, counted only
BANDS = ((59, "very dark"), (109, "dark"), (175, "middle"), (215, "light"), (255, "very light"))
M_LOW, M_ALU, M_HIGH = 110, 176, 215                     # study 0676 fix M: the greys it would turn into metal
M_GROUPS = ("Plates, blocks & brackets", "Colour #")     # … and only where the grey landed in one of these groups
KINDS = ("plate", "block", "tube", "profile", "turned", "fastener", "casting", "other shape")
CLASSES = ("steel", "aluminium", "stainless", "cast", "plastic", "other material", "none")
STEP_ENDINGS = (".step", ".stp")


# ---------------------------------------------------------------------------- colours and materials

def rgb(text) -> tuple | None:
    t = str(text or "").strip()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", t):
        return None
    return tuple(int(t[i:i + 2], 16) for i in (1, 3, 5))


def spread(c: tuple) -> int:
    return max(c) - min(c)


def band(c: tuple) -> str:
    return next(word for top, word in BANDS if max(c) <= top)


def material_class(look_id: str | None) -> str:
    """The CAD material as a class only, from the library look its name stands for."""
    if not look_id:
        return "none"
    if look_id.startswith("cast_iron"):
        return "cast"
    if look_id.startswith("stainless"):
        return "stainless"
    if look_id.startswith("aluminium"):
        return "aluminium"
    if look_id.startswith(("steel", "chrome", "galvanized", "zinc", "black_oxide", "nickel")):
        return "steel"
    if look_id.startswith(("plastic", "polycarbonate", "acrylic", "nylon", "pom", "abs", "ptfe", "pe_", "pvc")):
        return "plastic"
    return "other material"


def look_with_m(c: tuple, group: str, look: str) -> str:
    """The look study 0676's fix M would give ('' = it leaves the part as it is)."""
    if look != "paint_satin" or spread(c) > SPREAD or not M_LOW <= max(c) <= M_HIGH or not group.startswith(M_GROUPS):
        return ""
    return "aluminium_machined" if max(c) >= M_ALU else "steel_machined"


# ---------------------------------------------------------------------------- the shape

def shape_kind(points, triangles) -> str:
    """plate, block, tube, profile, turned or other shape, from a part's mesh (any unit)."""
    import numpy as np
    p = np.asarray(points, dtype=np.float64)
    t = np.asarray(triangles, dtype=np.int64)
    if len(t) < 4:
        return "other shape"
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    cross = np.cross(b - a, c - a)
    twice = np.linalg.norm(cross, axis=1)
    keep = twice > 0
    if not keep.any():
        return "other shape"
    a, b, c, cross, twice = a[keep], b[keep], c[keep], cross[keep], twice[keep]
    normal = cross / twice[:, None]
    area = twice / 2
    total = area.sum()
    mid = (a + b + c) / 3
    # the part's own directions: the file's axes, or (for a part drawn at an angle) those its flat faces show
    frames = [np.eye(3), np.linalg.eigh((normal * area[:, None]).T @ normal)[1].T]
    used = p[np.unique(t)]
    frame = min(frames, key=lambda f: float(np.prod(np.ptp(used @ f.T, axis=0))))
    q = used @ frame.T
    low, size = q.min(axis=0), np.ptp(q, axis=0)
    if size.min() <= 0:
        return "plate" if size.max() > 0 else "other shape"
    normal, mid = normal @ frame.T, mid @ frame.T - (low + size / 2)
    volume = abs(float(np.einsum("ij,ij->i", a - used[0], np.cross(b - used[0], c - used[0])).sum())) / 6
    fill = volume / float(np.prod(size))
    s, m, big = np.sort(size)

    for k in range(3):                                   # turned about axis k: round all the way about it
        i, j = [x for x in range(3) if x != k]
        if abs(size[i] - size[j]) > 0.05 * max(size[i], size[j]):
            continue
        r = np.hypot(mid[:, i], mid[:, j])
        along = np.abs(normal[:, j] * mid[:, i] - normal[:, i] * mid[:, j]) / np.where(r > 0, r, 1)
        if area[along < 0.15].sum() < 0.92 * total:
            continue
        across, length = max(size[i], size[j]), size[k]
        if length <= 0.15 * across:
            return "plate"
        if length >= 2 * across and volume / (np.pi / 4 * across ** 2 * length) < 0.7:
            return "tube"
        return "turned"

    long_axis = int(np.argmax(size))
    sideways = area[np.abs(normal[:, long_axis]) < 0.2].sum() / total
    if big >= 4 * m and sideways >= 0.8 and (fill < 0.7 or s > 0.3 * m):
        return "profile"                                 # one section all along it: I, U, L, box, bar
    if s <= 0.15 * m:
        return "plate"
    return "block" if fill >= 0.35 else "other shape"


# ---------------------------------------------------------------------------- the text

def report(rows: list, totals: dict) -> str:
    """rows: (colour (r, g, b), kind, class, look now, look with M, mesh key) per part placed."""
    greys = [r for r in rows if spread(r[0]) <= SPREAD]
    table = collections.defaultdict(lambda: [0, set()])
    for c, kind, cls, look, new, key in greys:
        hit = table[("#%02X%02X%02X" % c, band(c), kind, cls, look, new or "no change")]
        hit[0] += 1
        hit[1].add(key)
    changed = [r for r in greys if r[4]]
    out = [
        "Fresing Render - grey CAD colours check",
        "",
        "What is in this file: numbers about the grey parts of one model, and nothing else.",
        "No part name, no file name, no folder, no person, no picture.",
        "A grey colour is written as its code (#B0B0B0 is a light grey). The other words are fixed words",
        "of this check: the kind of shape, the material family, and the app's own looks.",
        "",
        f"Grey means: red, green and blue differ by at most {SPREAD} of 255.",
        "How light: very dark up to 59, dark up to 109, middle up to 175, light up to 215, very light above.",
        f"The idea being checked: grey satin paint on plates and blocks becomes bare metal ({M_LOW} to {M_HIGH};",
        f"aluminium from {M_ALU}, steel below). This check changes nothing in your model.",
        "",
        f"Read from: {totals['source']}",
        f"Parts placed: {totals['parts']}",
        f"  with no CAD colour: {totals['no colour']}",
        f"  grey: {len(greys)}",
        f"  nearly grey (differ by {SPREAD + 1} to {NEARLY}): {sum(1 for r in rows if SPREAD < spread(r[0]) <= NEARLY)}",
        f"Sub-assemblies merged into one object (not looked at): {totals['merged']}",
        f"Grey parts that would become bare metal: {len(changed)} "
        f"(different parts: {len({r[5] for r in changed})})",
        "",
        "Grey parts, per colour, shape, material, look now and look with the idea:",
        "colour | how light | shape | CAD material | look now | would become | parts | different parts",
    ]
    for key, (n, meshes) in sorted(table.items(), key=lambda kv: (-kv[1][0], kv[0])):
        out.append(" | ".join(key) + f" | {n} | {len(meshes)}")
    if not table:
        out.append("(no grey parts)")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------- reading the model (in Blender)

def app():
    """The app's package, under whatever name this Blender installed it."""
    def find():
        return next((n for n in list(sys.modules) if n.split(".")[-1] == "fresing_render"
                     and n + ".blender.build" in sys.modules), None)
    name = find()
    if name is None:
        import addon_utils
        for mod in addon_utils.modules():
            if mod.__name__.split(".")[-1] == "fresing_render":
                addon_utils.enable(mod.__name__, default_set=False)
        name = find()
    if name is None:
        raise RuntimeError("Fresing Render is not switched on in this Blender")
    return name


def collect(scene, name: str) -> tuple:
    """(rows, totals) of the open project. ``name``: the app's package."""
    import numpy as np
    build = importlib.import_module(name + ".blender.build")
    cad = importlib.import_module(name + ".core.cad_materials")
    lib = importlib.import_module(name + ".core.materials_lib")
    rules = importlib.import_module(name + ".core.rules")
    types = importlib.import_module(name + ".core.part_types")
    looks = {g.name: str(g.material) for g in scene.fresing.groups}
    shapes, rows = {}, []
    totals = {"parts": 0, "no colour": 0, "merged": 0}
    for ob in build.iter_parts(scene):
        if ob.type != "MESH" or ob.get(build.PROP_EXCLUDED):
            continue
        if ob.get("fr_members"):                          # a merged sub-assembly: many parts in one object
            totals["merged"] += 1
            continue
        totals["parts"] += 1
        colour = rgb(ob.get(build.PROP_COLOR, ""))
        if colour is None:
            totals["no colour"] += 1
            continue
        if spread(colour) > NEARLY:
            continue
        me = ob.data
        if me.name not in shapes:
            me.calc_loop_triangles()
            pts = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", pts)
            tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
            me.loop_triangles.foreach_get("vertices", tri)
            shapes[me.name] = shape_kind(pts.reshape(-1, 3), tri.reshape(-1, 3))
        part = str(ob.get(build.PROP_NAME, ""))           # read to sort it, never written
        material = str(ob.get(build.PROP_CAD_MATERIAL, ""))
        hit = cad.lookup(material) if material else None
        cls = material_class(hit[0] if hit else None)
        group = str(ob.get(build.PROP_GROUP, ""))
        facts = rules.facts_for(part, build.path_of(ob), ob.get(build.PROP_COLOR, ""), cad_material=material)
        if facts.fastener is not None or group.startswith("Fasteners"):
            kind = "fastener"
        elif cls == "cast" or group.startswith(types.D.MATERIAL_GROUPS.get("cast_iron", "Cast iron")):
            kind = "casting"
        else:
            kind = shapes[me.name]
        look = looks.get(group, "")
        look = look if look in lib.MATERIALS else "own look"
        rows.append((colour, kind, cls, look, look_with_m(colour, group, look), me.name))
    return rows, totals


def run(path: str, out: str) -> None:
    import bpy
    name = app()
    ending = os.path.splitext(path)[1].lower()
    if ending == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        source = "a saved project"
    elif ending in STEP_ENDINGS:
        for ob in list(bpy.context.scene.objects):
            if ob.type == "MESH":                         # the start-up cube, if there is one
                bpy.data.objects.remove(ob)
        ops_import = importlib.import_module(name + ".blender.ops_import")
        before, cache = list(ops_import._ROOT_OVERRIDE), tempfile.mkdtemp(prefix="grey_check_")
        ops_import.use_cache_root(cache)                  # nothing of this import stays behind in the app
        try:
            if bpy.ops.fresing.import_step(filepath=path, quality="draft") != {"FINISHED"}:
                raise RuntimeError("the STEP file could not be imported")
        finally:
            ops_import._ROOT_OVERRIDE[:] = before
            shutil.rmtree(cache, ignore_errors=True)
        source = "a STEP file, imported with the app's sorting"
    else:
        raise RuntimeError("pick a .blend, .step or .stp file")
    rows, totals = collect(bpy.context.scene, name)
    totals["source"] = source
    if not totals["parts"]:
        raise RuntimeError("no parts of an imported model in this file")
    with open(out, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(report(rows, totals))


def main(argv: list) -> int:
    args = dict(zip(argv[0::2], argv[1::2]))
    try:
        run(os.path.abspath(args["--file"]), os.path.abspath(args["--out"]))
    except Exception:
        traceback.print_exc()                            # on the screen only, never in the file
        return 1
    print("GREY CHECK DONE")
    return 0


if __name__ == "__main__" and "--" in sys.argv:
    code = main(sys.argv[sys.argv.index("--") + 1:])
    if code:
        sys.exit(code)
