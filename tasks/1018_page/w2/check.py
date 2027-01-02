"""PYTHONPATH=. python tasks/1018_page/w2/check.py path/to/1023g/build_check.py"""

import sys
import json
from pathlib import Path
import runpy

import bpy  # noqa: F401 import mathutils
from fresing_render.core import building_draw as D, building_gen as G
from fresing_render.core.building_pieces import roof_parts as RP

parts = runpy.run_path(str(Path(__file__).parents[1] / 'k' / 'check.py'))['parts']
sys.path.insert(0, str(Path(sys.argv[1]).absolute().parent))
import build_check


def inspect(b):
    d = D.draw(b, "close")
    assert d.level == D.CLOSE and not d.said
    return {(r.kind, *r.names) for r in build_check.inspect(list(parts(d)))}


if __name__ == '__main__':
    new = 0
    for style in ('nl_thirties', 'gb_thirties', 'it_old_town', 'plain'):
        for i in range(10):
            b = G.make('detached', i, style)
            after = inspect(RP.varied(b))
            before = inspect(b) if after else set()
            print(json.dumps([style, i, sorted(after), sorted(after - before)]), flush=True)
            new += len(after - before)
    assert not new
