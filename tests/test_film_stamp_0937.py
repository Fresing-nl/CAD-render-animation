"""Task 0937 (0933a 7, 0933d 3): a film that was stopped after 3 of 6 pictures and something in the project changed since.
Every kind of change either renders the first three again, or it does not matter for the picture – and then the picture is
made and compared, so nobody has to take the list's word for it."""

import os
import struct
import zlib

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import cameras, film_stamp, queue  # noqa: E402

SPLIT_FROM = "test_queue_fixes"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write_png(path, colour, size=32):
    """A picture with a chequered pattern: always the same number of bytes whatever its colour."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.where(((xx // 4 + yy // 4) % 2)[..., None] == 1, np.array(colour, np.uint8), 20).astype(np.uint8)
    raw = b"".join(b"\0" + row.tobytes() for row in a)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 0)) + chunk(b"IEND", b""))
    return str(path)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def new_project(out, model):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(out)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", model), quality="draft") == {"FINISHED"}
    sc.fresing.use_gpu = False
    return sc


def board(sc, name, image, at):
    """An upright board that shows a picture."""
    bpy.ops.mesh.primitive_plane_add(size=1.6, location=at, rotation=(1.5708, 0, 0))
    ob = bpy.context.object
    ob.name = name
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    if image.source == "SEQUENCE":
        tex.image_user.frame_duration, tex.image_user.frame_start, tex.image_user.use_auto_refresh = 6, 1, True
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials.append(mat)
    return ob


@pytest.fixture(scope="module")
def ground(tmp_path_factory):
    """The trencher that drives while the ground opens, with boards, a lamp and words of the user's own."""
    from mathutils import Matrix

    from fresing_render.blender import ground_cut_example as X
    tmp = tmp_path_factory.mktemp("ground")
    sc = new_project(tmp, X.MODEL)
    a = X.set_up_test(sc, 0.2)
    cam = cameras.add_camera(sc, "FRONT", 32.0, "Beside the slot")
    eye, look = X.camera_place()
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    write_png(tmp / "board.png", (200, 40, 30))
    for i in range(1, 7):
        write_png(tmp / f"row_{i:03d}.png", (20, 40 * i, 90))
    board(sc, "Board", bpy.data.images.load(str(tmp / "board.png")), (-1.0, -4.0, 1.4))
    row = bpy.data.images.load(str(tmp / "row_001.png"))
    row.source = "SEQUENCE"
    board(sc, "Row", row, (1.0, -4.0, 1.4))
    write_png(tmp / "in.png", (30, 200, 60))
    packed = bpy.data.images.load(str(tmp / "in.png"))
    packed.pack()
    board(sc, "Packed", packed, (3.0, -4.0, 1.4))
    bpy.ops.object.light_add(type="AREA", location=(1.0, -5.0, 3.0))
    bpy.context.object.name, bpy.context.object.data.energy = "Lamp", 200.0
    bpy.ops.object.text_add(location=(-1.5, -4.0, 2.4), rotation=(1.5708, 0, 0))
    bpy.context.object.name = "Words"
    bpy.ops.mesh.primitive_cube_add(size=0.6, location=(4.6, -4.0, 1.0))
    ob = bpy.context.object
    ob.name = "Box"
    ob.modifiers.new("Round", "BEVEL").width = 0.05
    bpy.ops.object.empty_add(location=(4.0, 0.0, 0.0))
    bpy.context.object.name = "Mark"
    second = sc.fresing.animations.add()
    second.name = "Another film"
    second.blocks.add().kind = "SCREEN"
    return finish(sc, a, tmp)


@pytest.fixture(scope="module")
def sea(tmp_path_factory):
    """The test crane with its boom going up, on the sea."""
    import types

    from fresing_render.blender import tour
    tmp = tmp_path_factory.mktemp("sea")
    sc = new_project(tmp, "test_crane_a.step")
    s = sc.fresing
    b = types.SimpleNamespace(scene=sc, s=s, root=None, out=str(tmp), models=[])
    tour._boom_joint(sc)
    sc.camera = cameras.add_camera(sc, "ISO", 35.0, "View")
    s.background, s.sea_state = "SEA", "CALM"
    a = tour._animation(b, "Boom up")
    tour._joint_step(a, "Boom", 0.0, 0.2, 0.6)
    return finish(sc, a, tmp)


class Project:
    def __init__(self, path, film):
        self.path, self.film, self.shut = path, film, {}

    def open(self):
        bpy.ops.wm.open_mainfile(filepath=self.path)
        return bpy.context.scene

    def look(self, sc, picture=True):
        """(the text of the film as it is now, its last picture)"""
        job = {"animation": self.film, "quality": "draft", "id": "x", "out_dir": os.path.dirname(self.path), "scale": 0.12}
        setup = queue._setup_animation(sc, job, lambda *_: None)
        text = queue.fingerprint(sc, setup)
        if not picture:
            return text, None
        path = os.path.join(job["out_dir"], "look.png")
        queue._render_frame(sc, setup, setup["frames"], path)
        im = bpy.data.images.load(path)
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        return text, px

    def first(self):
        if not self.shut:
            self.shut["text"], self.shut["picture"] = self.look(self.open())
        return self.shut["text"], self.shut["picture"]


def finish(sc, a, tmp) -> Project:
    a.fps, a.out_format, a.out_resolution, a.quality, a.video = "24", "square", "mail", "draft", "PNG"
    a.start_shot = ""
    path = str(tmp / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return Project(path, a.name)


def ob(name):
    return bpy.data.objects[name]


def cut(**kw):
    def change(sc, folder):
        for k, v in kw.items():
            setattr(sc.fresing.ground_cut, k, v)
    return change


def fr(**kw):
    def change(sc, folder):
        for k, v in kw.items():
            setattr(sc.fresing, k, v)
    return change


def bsdf(name, socket, value):
    def change(sc, folder):
        bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs[socket].default_value = value
    return change


def film(sc):
    return next(a for a in sc.fresing.animations if a.name in ("Look into the trench", "Boom up"))


def do(text):
    """A change written as one line of Python: ``sc`` the scene, ``s`` its Fresing settings, ``a`` the film, ``c`` the camera."""
    def change(sc, folder):
        exec(text, globals() | {"sc": sc, "s": sc.fresing, "a": film(sc), "c": sc.camera.data, "D": bpy.data, "folder": folder})
    return change


def part(sc):
    from fresing_render.blender.soil_example import named
    return named(sc, "CHAIN")


def same_file_new_content(name, colour):
    """Another picture under the same name, as large and as old as the one before."""
    def change(sc, folder):
        path = os.path.join(folder, name)
        with open(path, "rb") as fh:
            before, st = fh.read(), os.stat(path)
        write_png(path, colour)
        assert os.path.getsize(path) == len(before)
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        bpy.data.images[name].reload()

        def back():
            with open(path, "wb") as fh:
                fh.write(before)
        return back
    return change


def file_moved(sc, folder):
    """The picture lies in another folder now: the same picture."""
    path = os.path.join(folder, "elsewhere")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(folder, "board.png"), "rb") as fh, open(os.path.join(path, "other name.png"), "wb") as to:
        to.write(fh.read())
    bpy.data.images["board.png"].filepath = os.path.join(path, "other name.png")


def packed_anew(sc, folder):
    im = bpy.data.images["in.png"]
    with open(write_png(os.path.join(folder, "in2.png"), (30, 60, 200)), "rb") as fh:
        data = fh.read()
    im.pack(data=data, data_len=len(data))


def the_unit(sc, folder):
    """A job carries the units on the screen when it was queued: now feet."""
    from fresing_render.core import units
    was = units.current()
    units.set_current(units.IMPERIAL_CHOICE)
    return lambda: units.set_current(was)


def units_of_the_outputs(sc, folder):
    from fresing_render.blender import units_choice
    from fresing_render.core import units
    units_choice.set_output(units.IMPERIAL_CHOICE)


# what is seen: rendered again
GROUND = {
    # materials and pictures
    "a colour": bsdf("Board", "Roughness", 0.1),
    "a part's look": do("m = part(sc).material_slots[0].material; m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.33"),
    "another look on a part": do("part(sc).material_slots[0].link = 'OBJECT'; part(sc).material_slots[0].material = D.materials['Row']"),
    "a picture file": same_file_new_content("board.png", (30, 40, 200)),
    "a later picture of a row": same_file_new_content("row_001.png", (99, 9, 99)),
    "a packed picture": packed_anew,
    "a picture's colours": do("D.images['board.png'].colorspace_settings.name = 'Non-Color'"),
    "how a picture repeats": do("next(n for n in D.materials['Board'].node_tree.nodes if n.type == 'TEX_IMAGE').extension = 'CLIP'"),
    "a wire taken off": do("D.materials['Board'].node_tree.links.remove(next(k for k in D.materials['Board'].node_tree.links if k.from_node.type == 'TEX_IMAGE'))"),
    # lamps and light
    "a lamp's strength": do("ob('Lamp').data.energy = 400"),
    "a lamp's colour": do("ob('Lamp').data.color = (1, 0.4, 0.2)"),
    "a lamp's size": do("ob('Lamp').data.size = 2.5"),
    "a lamp moved": do("ob('Lamp').location.z += 1"),
    "the light's look": fr(lighting="DARK"),
    "the light's strength": fr(light_strength=1.6),
    "the light turned": fr(light_rotation=1.0),
    "brighter": fr(exposure=0.7),
    "the background": fr(background="FACTORY"),
    "the background's colour": do("s.background_color = (0.9, 0.1, 0.1, 1.0)[:len(s.background_color)]"),
    # shapes
    "a point of a shape": do("ob('Box').data.vertices[0].co.x -= 0.2"),
    "a modifier": do("ob('Box').modifiers['Round'].width = 0.2"),
    "a new modifier": do("ob('Box').modifiers.new('More', 'ARRAY')"),
    "a text": do("ob('Words').data.body = 'Tent'"),
    "a part hidden": do("ob('Box').hide_render = True"),
    "a part moved": do("ob('Box').location.x += 0.1"),
    "a new thing": do("bpy.ops.mesh.primitive_cube_add(size=0.5, location=(2, -4, 0.5))"),
    "a part not seen by the camera": do("ob('Box').visible_camera = False"),
    "a collection not rendered": do("k = D.collections.new('Off'); sc.collection.children.link(k); k.objects.link(ob('Box')); "
                                    "sc.collection.objects.unlink(ob('Box')) if ob('Box').name in sc.collection.objects else None; k.hide_render = True"),
    # the camera
    "the lens": do("c.lens = 40"),
    "the camera moved": do("sc.camera.location.z += 0.5"),
    "the focus": do("c.dof.use_dof = True; c.dof.focus_distance = 2.0"),
    "the camera shifted": do("c.shift_x = 0.1"),
    "another camera": do("k = sc.camera.copy(); k.data = c.copy(); sc.collection.objects.link(k); k.location.x += 1; sc.camera = k"),
    # the film
    "a step's length": do("a.blocks[1].duration = 0.05"),
    "a step's end": do("a.blocks[0].to_dist = 5.0"),
    "a step switched off": do("a.blocks[1].enabled = False"),
    "a new step": do("b = a.blocks.add(); b.kind = 'FADE_OUT'; b.start, b.duration = 0.1, 0.1"),
    "pictures a second": do("a.fps = '30'"),
    "the size": do("a.out_resolution = 'preview'"),
    "a key of your own": do("ob('Box').keyframe_insert('location', frame=1); ob('Box').location.x += 1; ob('Box').keyframe_insert('location', frame=5)"),
    # the look into the ground: what shows from picture 4 on counts too
    "cut: off": cut(on=False),
    "cut: length": cut(length=6.0),
    "cut: ahead": cut(shift=2.0),
    "cut: side": cut(side="RIGHT"),
    "cut: face": do("s.ground_cut.beside, s.ground_cut.beside_at = 'TYPED', -0.2"),
    "cut: in front": cut(front="AWAY"),
    "cut: width": cut(front="PIT", wide=2.0),
    "cut: depth": cut(deep_on=True, deep=5.0),
    "cut: opening": cut(window="WHOLE"),
    "cut: slot": cut(slot="NONE"),
    "cut: borders": cut(borders="UNEVEN"),
    "cut: layers": do("k = s.ground_cut.layers.add(); k.name, k.kind, k.thick = 'Clay', 'CLAY', 0.7"),
    "cut: groundwater": cut(water_on=True, water=0.8),
    "cut: scale": cut(staff=False),
    "cut: scale's look": cut(staff_look="LINE"),
    "cut: scale's place": cut(staff_at=70.0),
    "cut: depth line": cut(mark=False),
    "cut: depth line's place": cut(mark_at=30.0),
    "cut: depth line's part": do("s.ground_cut['mark_part'] = None"),
    "cut: words": cut(mark_text="Pipe"),
    "cut: text size": cut(mark_size=180.0),
    "cut: names": cut(names=False),
    "cut: thickness": cut(thicks=True),
    "cut: side of the marks": cut(mark_side="RIGHT"),
    "cut: colours": cut(brand=False, text_colour=(1, 0, 0), line_colour=(0, 1, 0)),
    "cut: line thickness": cut(line_thick=300.0),
    "cut: plate": cut(plate="OUTLINE"),
    "cut: bold": cut(bold=True),
    "cut: the brand kit's colours": do("s.brand_color1 = s.brand_color2 = (0.9, 0.1, 0.6)[:len(s.brand_color1)]"),
    "the unit": the_unit,
    "the unit of the outputs": units_of_the_outputs,
}
# what no picture shows: the pictures stay, and the last one is the same pixel by pixel
GROUND_NOT = {
    "nothing": do("pass"),
    "the picture shown": do("sc.frame_set(4)"),
    "what is ticked": do("[o.select_set(True) for o in sc.objects[:5] if o.name in bpy.context.view_layer.objects]"),
    "the same picture elsewhere": file_moved,
    "the folder of the renders": do("s.out_folder = folder + '/other'"),
    "another film": do("s.animations['Another film'].blocks[0].duration = 9.0"),
    "a film more": do("s.animations.add().name = 'Third'"),
    "music": do("a.music_on = True; a.music_volume = 20 if hasattr(a, 'music_volume') else 0"),
    "the logo in the finished video": do("a.fin_logo = 'BR'"),
    "a part's colour in the view": do("D.materials['Board'].diffuse_color = (1, 0, 0, 1)"),
    "an unused material": do("D.materials.new('Spare').use_fake_user = True"),
    "the graphics card": fr(use_gpu=True),
    "where a node stands": do("D.materials['Board'].node_tree.nodes[0].location.x += 300"),
    "a new row of the clash check": do("s.clash.min_gap_mm = 7 if hasattr(s.clash, 'min_gap_mm') else 0"),
}
SEA = {
    "sea: waves": fr(sea_state="ROUGH"),
    "sea: foam": fr(sea_foam=False),
    "sea: moving": fr(sea_moving=False),
    "sea: level": fr(water_level=0.8),
    "sea: clearness": fr(sea_clarity=3.0),
    "sea: bottom": fr(sea_floor=True, sea_depth=6.0),
    "sea: cut away": fr(sea_cutaway=True),
    "sea: another place": fr(background="QUAY"),
    "weather: the sky": fr(sky_weather="OVERCAST"),
    "the sun's height": fr(sun_elevation=0.2),
    "the joint's end": do("a.blocks[0].to_angle = 0.9"),
}


def check(project, sc_change, seen):
    text, picture = project.first()
    sc = project.open()
    back = sc_change(sc, os.path.dirname(project.path))
    try:
        now, mine = project.look(sc, picture=not seen)
    finally:
        if back:
            back()
    if seen:
        assert not film_stamp.same(text, now), "the pictures from before would stay"
        return
    assert film_stamp.same(text, now), "nothing to see, and yet everything is rendered again"
    assert np.abs(mine - picture).max() <= 2 / 255, f"the picture is another one: {np.abs(mine - picture).max():.3f}"


@pytest.mark.parametrize("name", GROUND)
def test_ground_change_renders_again(ground, name):
    check(ground, GROUND[name], True)


@pytest.mark.parametrize("name", GROUND_NOT)
def test_ground_change_not_in_the_picture(ground, name):
    check(ground, GROUND_NOT[name], False)


@pytest.mark.parametrize("name", SEA)
def test_sea_change_renders_again(sea, name):
    check(sea, SEA[name], True)


def test_the_list_is_long_enough():
    assert len(GROUND) + len(SEA) >= 60
