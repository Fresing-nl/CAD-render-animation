"""Test tour set "libraries": the travel check, ambientCG and Blendkit in the Assets window – its build and its stops.

Task 0727 (0668 findings FG 10, H 11): the three functions had a PC-check line but no stop. Nothing here goes on the
internet: the stops explain what the app does and check it on made-up files in a temporary folder (ambientCG's zip
with its maps, two Blendkit downloads, a chair and a look that may not be passed on)."""

from __future__ import annotations

import os
import shutil
import tempfile

from ..tour import Build, LOOK, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("libraries", "Assets – travel check, ambientCG, Blendkit", "test_crane_a.step", added="0.2.587", changed="0.2.685", order=660)
def build_libraries(b: Build):
    """The test crane with a made-up Blendkit chair (Royalty Free) and a look whose licence says it may not be passed
    on – both stamped the way the asset libraries stamp what they bring."""
    import bpy

    from ...core import libraries as core
    sc = b.scene
    _look("PRODUCT")
    me = bpy.data.meshes.new("Tour chair")
    me.from_pydata([(0, 0, 0), (0.5, 0, 0), (0, 0.5, 0), (0, 0, 0.8)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
    chair = bpy.data.objects.new("Tour chair", me)
    sc.collection.objects.link(chair)
    look = bpy.data.materials.new("Tour look")
    me.materials.append(look)
    core.stamp(chair, core.sidecar("Chair", "prop", "blendkit", licence="royalty_free"))
    core.stamp(look, core.sidecar("Look", "material", "address", licence="Editorial", pass_on=False))
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    for name in ("travel_check", "ambientcg", "blendkit"):
        _shot(b, "@" + name)


def _check_travel_check(scene):
    import bpy

    from ...core import travel_check as core_tc
    from .. import travel_check as tc
    chair, look = bpy.data.objects["Tour chair"], bpy.data.materials["Tour look"]
    page, proj = tc.check(scene, "page"), tc.check(scene, "project")
    _check({r.item.name for r in page.listed} == {chair.name, look.name}, f"the page lists "
           f"{core_tc.question(page) or 'nothing'}")
    _check([r.item.name for r in proj.listed] == [look.name] and [r.item.name for r in proj.info] == [chair.name],
           f"the project copy lists {core_tc.question(proj) or 'nothing'}")
    a = tc.apply(scene, "page", "grey")
    try:
        _check(not chair.visible_get() and any(o.name.startswith(tc.STAND_IN) for o in scene.objects),
               "Grey box did not put a box where the chair stood")
    finally:
        a.restore()
    _check(chair.visible_get() and chair.data.materials[0] == look, "the project was not put back after the page")
    return (f"the page asks about {len(page.listed)} items, the project copy about {len(proj.listed)} (+1 info line); "
            "Grey box puts everything back")


def _check_ambientcg(scene):
    import json
    import zipfile

    import bpy

    from ...core import ambientcg as AC
    from ...core import libraries as core
    from ...core import texture_maps as TM
    from .. import texture_material
    _check(AC.OFFLINE.startswith("ambientCG cannot be reached right now"), "the one line for a down server changed")
    work = tempfile.mkdtemp(prefix="fr tour ambientcg é ")
    mat, imgs = None, []
    try:
        names = ("Color", "Roughness", "Displacement", "AmbientOcclusion", "NormalGL")
        with zipfile.ZipFile(os.path.join(work, "T_2K-JPG.zip"), "w") as z:
            for n in names:
                img = bpy.data.images.new("fr tour ambientcg", 16, 16)
                img.pixels = [0.5, 0.4, 0.3, 1.0] * 256
                tmp = os.path.join(work, f"{n}.png")
                img.filepath_raw, img.file_format = tmp, "PNG"
                img.save()
                bpy.data.images.remove(img)
                z.write(tmp, f"T_2K-JPG_{n}.jpg")
            z.writestr("T_PREVIEW.png", b"x")
            z.writestr("T.usda", b"x")
        folder = os.path.join(work, "T_2k")
        got = AC.extract(os.path.join(work, "T_2K-JPG.zip"), folder, "material")
        _check(len(got["files"]) == 4, f"{len(got['files'])} maps came out of the zip: {got['files']}")
        maps = TM.recognise([os.path.join(folder, f) for f in got["files"]])
        texture_material.write_folder(folder, "T 001", maps, 1.0, AC.sidecar({"id": "T", "name": "T 001"}, "material", "0"),
                                      ident="acg-T")
        with open(os.path.join(folder, "material.json"), encoding="utf-8") as fh:
            name = json.load(fh)["blend"]["material"]
        blend = os.path.join(folder, "material.blend")
        with bpy.data.libraries.load(blend, link=False) as (src_data, dst):
            _check(name in src_data.materials, f"material.blend holds {list(src_data.materials)}, not {name!r}")
            dst.materials = [name]
        mat = dst.materials[0]
        imgs = [n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image]
        _check(len(imgs) == 4 and all(i.packed_file for i in imgs), f"{len(imgs)} pictures, packed: "
               f"{[bool(i.packed_file) for i in imgs]}")
        st = core.read_stamp(mat)
        _check(st and st["source"] == "ambientcg" and st["licence"] == "CC0-1.0"
               and st["source_url"] == "https://ambientcg.com/a/T", f"fr_lib on the material says {st}")
        return f"a made-up zip's maps ({TM.summary(maps)}) became the material {name!r}: CC0, ambientCG, packed"
    finally:
        for im in imgs:
            bpy.data.images.remove(im)
        if mat is not None:
            bpy.data.materials.remove(mat)
        for lib in [lb for lb in bpy.data.libraries if os.path.normpath(bpy.path.abspath(lb.filepath))
                    .startswith(os.path.normpath(work))]:
            bpy.data.libraries.remove(lib)
        shutil.rmtree(work, ignore_errors=True)


def _check_blendkit(scene):
    import bpy

    from ...core import blendkit as core
    from ...core import libraries as lcore
    from .. import lib_blendkit as bk
    from .. import libraries
    work = tempfile.mkdtemp(prefix="fr tour blendkit é ")
    root = os.path.join(work, "blenderkit_data")
    old_env, real_name = os.environ.get("XDG_DATA_HOME"), bk.module_name
    pol = libraries.policy
    try:
        os.environ["XDG_DATA_HOME"] = work
        for folder, name, lic in (("bench_abc", "Bench", "royalty_free"), ("cone_def", "Cone", "cc_zero")):
            me = bpy.data.meshes.new(name)
            me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
            ob = bpy.data.objects.new(name, me)
            ob.asset_mark()
            ob.asset_data.tags.new(f"license:{lic}")
            path = os.path.join(root, "models", folder, folder + ".blend")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            bpy.data.libraries.write(path, {ob}, path_remap="NONE")
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        junk = os.path.join(root, "models", "junk_1")
        os.makedirs(junk, exist_ok=True)
        with open(os.path.join(junk, "junk_1.blend"), "wb") as f:
            f.write(b"not a blend file")
        bk.module_name = lambda: "bl_ext.user_default.blenderkit"
        bk.forget()
        bk.sync()
        _check(("blendkit", core.SOURCE_LABEL) in libraries.picker_sources(), "the source Blendkit (on this PC) is missing")
        bk.refresh(force=True, wait=True)
        bk.read_all_now()
        got = {i.name: i for i in bk.entries("prop")}
        _check(set(got) == {"Bench", "Cone", "junk"}, f"the downloads listed: {sorted(got)}")
        _check(got["Bench"].badge == "RF" and got["Cone"].badge == "CC0" and got["junk"].badge == "?",
               "the licences read from the files are not RF / CC0 / ?")
        libraries.policy = lambda: lcore.allowed({"assets": {"online": False}}) | {"rows": []}
        _check(not bk.allowed() and "blendkit" not in [k for k, _ in libraries.picker_sources()],
               "the company switch did not hide Blendkit")
        _check(core.GET_URL == "https://blendkit.com/get-blendkit", "the address of their page changed")
        return "3 made-up downloads listed (RF, CC0, \"see Blendkit\"); the company switch hides the source"
    finally:
        libraries.policy = pol
        bk.module_name = real_name
        bk.forget()
        bk.sync()
        if old_env is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = old_env
        shutil.rmtree(work, ignore_errors=True)


stop("travel_check", LOOK, "libraries", "Travel check",
     "The test crane with a made-up chair (Royalty Free) and a look whose licence does not allow passing it on. "
     "Export a web 3D page: the question lists both – Leave them out, Replace by a grey box or Export anyway; File > "
     "Save Copy… asks about the look only (the chair is fine as part of a project) and puts nothing back wrong in the "
     "open project. Nothing is uploaded or reported anywhere.",
     where="5 Scene & Render > Web 3D model > Export…; File > Save Copy…", check=_check_travel_check, since="0.2.587",
     order=376)

stop("ambientcg", LOOK, "libraries", "ambientCG materials",
     "What a download from ambientCG does, tried on a made-up zip in ambientCG's own file names (nothing is downloaded "
     "here): only the maps the app uses come out, and a material is made from them – box-mapped, 1 m per picture, the "
     "pictures packed inside, labelled \"from ambientCG\" with CC0 and their link. In the Assets window the list is "
     "read at most once a day and searched on this PC; a file is downloaded only when you press Use or Keep…; a "
     "server that is down is one grey line.",
     where="Fresing > Assets… (Materials and 360° photos: ambientCG)", check=_check_ambientcg, since="0.2.587",
     order=377)

stop("blendkit", LOOK, "libraries", "Blendkit downloads",
     "Under the Assets window's Source list a line says Blendkit: Get… opens Blendkit's own page (nothing is sent to "
     "them), Open shows their panel. What you downloaded from them shows up as \"Blendkit (on this PC)\" with the "
     "licence their file gives – here three made-up downloads: Royalty Free, CC0 and one with no licence that says "
     "\"see Blendkit\". A company's set-up file can hide the line.",
     where="Fresing > Assets… (Source: Blendkit (on this PC))", check=_check_blendkit, since="0.2.587", order=378)
