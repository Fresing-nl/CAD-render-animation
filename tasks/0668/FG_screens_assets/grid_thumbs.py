"""0668 G: the Assets window's grid draws EVERY item of the list (no paging), and each drawn tile asks its source for
its picture – so one draw of the 360° photos tab queues a thumbnail download for every Poly Haven item, not "only of
the tiles shown" (docs/COMPANY-USE.md row 10). Also the time of one draw of the grid's Python with N items.
A stand-in layout records the calls; nothing is fetched (the queue is counted, not worked).
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/grid_thumbs.py"""
import json, os, sys, tempfile, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
tmp = tempfile.mkdtemp()
os.environ["FRESING_LIBRARIES_FILE"] = os.path.join(tmp, "libraries.json")
import bpy
import fresing_render
from fresing_render.blender import lib_polyhaven as L, lib_ambientcg, asset_sources, material_picker, ui_asset_picker as UA
from fresing_render.core import polyhaven as PH
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
asset_sources.online = lambda: True
L.root = lambda: os.path.join(tmp, "ph")
L._version = lambda: "0.2.999"
material_picker.window_open = lambda: True
lib_ambientcg.allowed = lambda: False
L.refresh = lambda *a, **k: False          # no fetch of the list: we give it
queued = []
L._Q.put = lambda aid: queued.append(aid)
L._thumb_worker = lambda: None
raw = json.load(open(os.path.join(ROOT, "tests/data/polyhaven/assets_hdris.json")))
one = next(iter(raw.values()))

class Lay:
    def __init__(self): self.n = 0
    def __getattr__(self, name):
        def f(*a, **k):
            self.n += 1
            return self
        return f
    def __setattr__(self, k, v):
        object.__setattr__(self, k, v)

st = bpy.context.window_manager.fresing_matpick
st.tab = next(t for t in ("HDRIS", "PHOTOS", "HDRI") if t in [i.identifier for i in st.bl_rna.properties["tab"].enum_items]) \
    if "tab" in st.bl_rna.properties else st.tab
print("tab:", st.tab, "kind:", UA.kind_of(st))
for N in (50, 800):
    data = {f"sky_{i:04d}": dict(one, name=f"Sky {i}") for i in range(N)}
    L._S["lists"]["hdri"] = PH.parse_list(data, "hdri")
    L._S["fetched"]["hdri"] = time.time()
    L._changed()
    queued.clear()
    L._S["thumb_busy"].clear()
    lay = Lay()
    t = time.perf_counter()
    UA._grid(lay, bpy.context, st, 900.0, UA.kind_of(st))
    dt = time.perf_counter() - t
    print(f"{N} Poly Haven 360° photos in the list: one draw of the grid {dt*1000:.0f} ms, {lay.n} layout calls, "
          f"thumbnails queued for download by that one draw: {len(queued)}")
