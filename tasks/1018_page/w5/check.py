"""Supply the folder with 1023g's build_check.py on PYTHONPATH as well as the checkout.
Run on 1018u and w5. Compare the output, including the vertex and triangle digests.
"""
import hashlib
from types import SimpleNamespace

import bpy  # noqa: F401
import build_check

from fresing_render.core import building_draw as D, building_gen as G


for style, kind, number in [('nl_thirties', 'row', 24), ('it_old_town', 'shop', 75)]:
    drawn = D.draw(G.make(kind, number, style), 'close')
    parts, h = [], hashlib.sha256()
    for i, pack in enumerate([drawn.mesh, *(p.placed() for p in drawn.puts)]):
        name = 'body' if not i else str(drawn.puts[i-1].key[0])
        parts.append(SimpleNamespace(name=name, node=i, V=pack.V, T=pack.fan()))
        h.update(pack.V.tobytes())
        h.update(parts[-1].T.tobytes())
    faults = build_check.inspect(parts)
    print(style, number, len(parts), h.hexdigest(), len(faults), flush=True)
    for fault in faults:
        print(fault)
