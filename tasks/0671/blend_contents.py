"""Task 0671: what a kept compat project holds – per kind of datablock: count and the biggest items (meshes by
vertex count, images packed or not, text blocks by length, custom properties by size of their JSON / repr).

    ~/venv/bin/python tasks/0671/blend_contents.py <file.blend> [...]
"""
import sys

import bpy


def size(v):
    try:
        return len(repr(v.to_dict() if hasattr(v, "to_dict") else (v.to_list() if hasattr(v, "to_list") else v)))
    except Exception:  # noqa: BLE001
        return 0


for path in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]:
    bpy.ops.wm.open_mainfile(filepath=path)
    D = bpy.data
    print(f"== {path}")
    print(f"  objects {len(D.objects)}, meshes {len(D.meshes)}, materials {len(D.materials)}, node groups "
          f"{len(D.node_groups)}, images {len(D.images)}, texts {len(D.texts)}, actions {len(D.actions)}")
    meshes = sorted(D.meshes, key=lambda m: -len(m.vertices))[:6]
    print("  biggest meshes:", [(m.name[:40], len(m.vertices), len(m.polygons), m.users) for m in meshes])
    print("  packed images:", [(i.name[:40], i.size[:], i.packed_file.size if i.packed_file else 0)
                               for i in D.images if i.packed_file])
    print("  texts:", [(t.name[:40], len(t.as_string())) for t in D.texts])
    props = []
    for coll in (D.scenes, D.objects, D.meshes, D.materials, D.collections, D.node_groups):
        for idb in coll:
            for k in idb.keys():
                props.append((size(idb[k]), f"{idb.__class__.__name__}:{idb.name[:30]}[{k}]"))
    props.sort(reverse=True)
    print("  biggest custom properties:", props[:8])
