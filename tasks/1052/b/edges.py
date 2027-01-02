"""Diagnostic pictures. Run from the repository with PYTHONPATH=.:tests.
The geometry is Blender's evaluated geometry. Plain colours distinguish the two sides.
"""
from pathlib import Path
import time

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
import fresing_render
from fresing_render.blender import make_place as mp, maker_terrain as mt, place_outline, surroundings
from fresing_render.core import geo, mapdata, place_store, real_place, terrain
from test_place_outline import CIRCLE, INLET, HAND

HERE = Path(__file__).parent
Q = place_store.Square.of(51, 4, 200)


def patch(kind):
    t = terrain.Terrain.new(200, 200, 1.)
    x,y = t.grid(t.whole())
    items = []
    z = x*0.
    if kind == "slope":
        z = x*.24+y*.17+4*np.sin(y*.08)
    if kind == "shore":
        points = np.array([(-200,-20),(-50,-10),(0,-20),(50,20),(200,30)])
        coast = np.column_stack(geo.Local(51,4).ll(*points.T))
        items.append(mapdata.Thing("w8","coast","coastline",{"natural":"coastline"},coast, tuple(range(5))))
        z = (y-np.interp(x,*points.T))*.13
    return real_place.make(mapdata.MapData(items),51,4,200,ground=z)


def shot(scene, label, rows, kind):
    dg = bpy.context.evaluated_depsgraph_get()
    drawing = bpy.data.scenes.new("Outline check")
    r = drawing.render
    r.engine = "CYCLES"
    drawing.cycles.samples = 2
    drawing.cycles.use_denoising = False
    r.resolution_percentage = 100
    r.resolution_x = r.resolution_y = 456
    r.image_settings.file_format = "PNG"
    drawing.world = bpy.data.worlds.new("Light")
    drawing.world.color = (.72,.77,.83)
    sun = bpy.data.lights.new("Morning", "SUN")
    sun.energy = 3
    lamp = bpy.data.objects.new("Light", sun)
    lamp.rotation_euler = (.55,-.6,.1)
    drawing.collection.objects.link(lamp)
    data = bpy.data.cameras.new("Edge")
    camera = bpy.data.objects.new("Edge",data)
    drawing.collection.objects.link(camera)
    drawing.camera = camera
    data.clip_end = 2000.
    source = mt.tiles(scene)
    sea = [o for o in surroundings._objects(scene) if o.get(surroundings.TAG)=="sea"]
    if kind=="shore":
        assert sea
    outlines = bpy.data.collections.new("Far land inside fetch")
    scene.collection.children.link(outlines)
    uncut = []
    if mt.current(scene).outline is not None:
        place_outline.extend(scene,outlines)
        # Far land restores the full sea. Keep that version for the
        # lower row before putting back the cut for the upper row.
        for ob in sea:
            full = ob.copy()
            scene.collection.objects.link(full)
            uncut.append(full)
        place_outline.sea(scene)
    dg = bpy.context.evaluated_depsgraph_get()
    land, cut_sea = [], []
    areas = []
    for group,color in ((source,(.20,.42,.12)),(list(outlines.objects),(.49,.32,.16)),(sea,(.025,.20,.38)),(uncut,(.025,.20,.38))):
        mat = bpy.data.materials.new("Plain")
        mat.diffuse_color = (*color,1)
        mat.use_nodes = True
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*color, 1)
        area = 0.
        for ob in group:
            ev = ob.evaluated_get(dg)
            if not len(ev.data.polygons):
                continue
            me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
            area += sum(tr.area*abs(tr.normal.z) for tr in me.loop_triangles)
            me.materials.clear()
            me.materials.append(mat)
            me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
            me.polygons.foreach_set("use_smooth", np.zeros(len(me.polygons), bool))
            copy = bpy.data.objects.new("Surface",me)
            copy.matrix_world = ob.matrix_world
            drawing.collection.objects.link(copy)
            if uncut and ob in sea:
                cut_sea.append(copy)
            if ob in list(outlines.objects) or ob in uncut:
                land.append(copy)
        areas.append(area)
    print("AREA", kind,label,areas, "difference",sum(areas[:2])-256**2,flush=True)
    imgs = []
    for name in ("above","near"):
        for o in cut_sea:
            o.hide_render = name=="near"
        for o in land:
            o.hide_render = name=="above"
        if name=="above":
            camera.location=(0,0,200)
            data.type="ORTHO"
            data.ortho_scale=280
        else:
            x,y = {"Circle":(64,63),"Seven corners":(10,13),"Hand":(66,55),"Square":(105,121)}[label]
            if kind == "shore":
                x,y = {"Circle":(87,22),"Seven corners":(96,23),"Hand":(86,22),"Square":(127,25)}[label]
            target = Vector((x,y,mt.current(scene).height(x,y)))
            camera.location=target+Vector((21,-32,23))
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            data.type="PERSP"
            data.lens=30
        r.filepath = str(Path("/workspace/scratch") / f"{kind}-{label}-{name}.png")
        bpy.ops.render.render(scene=drawing.name,write_still=True)
        imgs.append(Image.open(r.filepath).convert("RGB"))
    rows.append(imgs)
    bpy.data.batch_remove(list(drawing.objects)+list(outlines.objects)+uncut)
    bpy.data.collections.remove(outlines)
    bpy.data.scenes.remove(drawing)


def run(kinds=("flat","slope","shore")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    labels = ["Square","Circle","Seven corners","Hand"]
    for kind in kinds:
        rows = []
        for label, shape in zip(labels,(None,CIRCLE,INLET,HAND)):
            sc.fresing.maker["place_shape"] = shape.to_json() if shape else ""
            start = time.perf_counter()
            result = mp.make_now(sc,lambda: patch(kind),Q,approved=mp._stamp(sc))
            print("MADE",kind,label,time.perf_counter()-start,result["warnings"],flush=True)
            shot(sc,label,rows,kind)
        im = Image.new("RGB",(1844,1035),"#182632")
        d = ImageDraw.Draw(im)
        font = ImageFont.truetype("DejaVuSans.ttf",30)
        for i,row in enumerate(rows):
            x = 4+460*i
            d.text((x+12,9),labels[i],font=font,fill="white")
            for j,img in enumerate(row):
                im.paste(img,(x,55+460*j))
        d.text((12,982),kind.capitalize()+"    /    200 m above the cut         •         Close view with adjoining ground in brown",font=font,fill="white")
        im.resize((1475,828),Image.Resampling.LANCZOS).save(HERE/(kind+".jpg"),quality=89)
    fresing_render.unregister()


if __name__=="__main__":
    run()
