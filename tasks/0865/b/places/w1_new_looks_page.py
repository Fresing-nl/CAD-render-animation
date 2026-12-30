"""0737 x 0820b: the workshop looks 0820b added, on the 3D page. Likeness = correlation of the page's colour with
Blender's own bake at 1,200 spots of the wall / floor (1 = the same). The old looks beside them as the yardstick.
Second number: the size of the picture on the page (m) against the look's own step."""
from common import *
import web3d_look as L, test_web3d_size as T3, tempfile as TF
from fresing_render.core import workshop as W, workshop_looks as WL, web3d_size as Z, web3d as C3
from fresing_render.blender import maker_workshop as MW
from fresing_render.blender import web3d_size as BZ
print("looks of 0820b without a size on the page:",
      [k for k, l in WL.LOOK.items() if k in ("cassette cassette_mix perforated standing_seam larch plaster brick_painted cast_concrete "
       "half_paint brick_white roof_tiles roof_green roof_solar floor_tiles wood_blocks door_timber concrete_worn concrete_stained "
       "concrete_patched steel_rails").split() and Z.workshop_rule(WL.ROOF_RECIPES.get(l.recipe, l.recipe), k, l.numbers) is None])
def shot(wall, floor):
    sc = T3.hall()
    for w in ("wAB", "wBC", "wCD", "wDA"): MW.set_wall(sc, w, material=wall)
    MW.set_room(sc, "r1", floor=floor); up()
    with TF.TemporaryDirectory() as d:
        import pathlib
        doc, binary, out = T3.export(sc, pathlib.Path(d), size=1024)
    for name, nrm, want in (("FR ws wall wAB", (0, -1, 0), wall), ("FR ws floor r1", (0, 0, 1), floor)):
        ob = bpy.data.objects[name]
        best = None
        for s in ob.material_slots:
            m = s.material
            if m is None or not str(m.get("fr_ws_key", "")).startswith(want): continue
            p = T3.spots_in(ob, m, nrm)
            if p is None: continue
            page, app = L.shown(doc, binary, name, p, nrm), L.blender_shows(ob, m, p, nrm)
            ok = np.isfinite(page).all(1)
            a, b = page[ok].mean(1), app[ok].mean(1)
            size = None
            for tri, uv, mat in L.triangles(doc, binary, name):
                if mat.get("name", "").startswith(m.name) or True:
                    ti = L.info(mat)
                    if ti is not None and size is None:
                        t = (ti.get("extensions") or {}).get("KHR_texture_transform")
            r = BZ.workshop_rule(m)
            print(f"{want:16s} likeness {np.corrcoef(a, b)[0,1]:6.2f}   page spread {a.std():.3f}  app spread {b.std():.3f}   mean {a.mean():.3f} / {b.mean():.3f}   has a size: {r is not None}")
for w, f in [a.split(",") for a in (sys.argv[1:] or ["brick,concrete", "brick_painted,floor_tiles", "cassette_mix,wood_blocks"])]:
    shot(w, f); sys.stdout.flush()
