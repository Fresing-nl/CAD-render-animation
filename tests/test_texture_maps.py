"""Task 0509 (owner's 0550 pick P2 (a)): a texture folder's maps recognised by their file names – every naming
style (Poly Haven, ambientCG, others), upper / lower case, .jpg / .png / .exr –, the real size guessed from the folder's
name, a readable name. Plain Python; the material itself is tested in tests/test_polyhaven.py (bpy)."""

import pytest

from fresing_render.core import texture_maps as TM

POLY_HAVEN = ["rough_concrete_diff_2k.jpg", "rough_concrete_rough_2k.jpg", "rough_concrete_nor_gl_2k.png",
              "rough_concrete_nor_dx_2k.png", "rough_concrete_disp_2k.png", "rough_concrete_ao_2k.jpg",
              "rough_concrete_arm_2k.jpg", "rough_concrete_metal_2k.exr"]
AMBIENTCG = ["Bricks076_2K-JPG_Color.jpg", "Bricks076_2K-JPG_Roughness.jpg", "Bricks076_2K-JPG_NormalGL.jpg",
             "Bricks076_2K-JPG_NormalDX.jpg", "Bricks076_2K-JPG_Displacement.jpg",
             "Bricks076_2K-JPG_AmbientOcclusion.jpg", "Bricks076_2K-JPG_Metalness.jpg", "Bricks076.png",
             "Bricks076_2K-JPG.usdc", "Bricks076_2K-JPG.mtlx"]
OTHERS = ["Wood Floor BaseColor.PNG", "wood floor - Normal.png", "WOOD_FLOOR_HEIGHT.TIF", "wood.floor.metallic.jpeg",
          "wood_floor_gloss.jpg", "wood_floor_albedo.exr", "readme.txt"]


def test_poly_havens_names():
    got = TM.recognise(POLY_HAVEN)
    assert got == {"colour": "rough_concrete_diff_2k.jpg", "rough": "rough_concrete_rough_2k.jpg",
                   "metal": "rough_concrete_metal_2k.exr", "ao": "rough_concrete_ao_2k.jpg",
                   "arm": "rough_concrete_arm_2k.jpg", "height": "rough_concrete_disp_2k.png",
                   "normal_gl": "rough_concrete_nor_gl_2k.png", "normal_dx": "rough_concrete_nor_dx_2k.png"}
    assert TM.role_of("rough_concrete_diff_2k.jpg") == "colour"        # the last map word wins, not "rough"


def test_ambientcgs_names():
    got = TM.recognise(AMBIENTCG)
    assert got == {"colour": "Bricks076_2K-JPG_Color.jpg", "rough": "Bricks076_2K-JPG_Roughness.jpg",
                   "metal": "Bricks076_2K-JPG_Metalness.jpg", "ao": "Bricks076_2K-JPG_AmbientOcclusion.jpg",
                   "height": "Bricks076_2K-JPG_Displacement.jpg", "normal_gl": "Bricks076_2K-JPG_NormalGL.jpg",
                   "normal_dx": "Bricks076_2K-JPG_NormalDX.jpg"}
    assert TM.role_of("Bricks076.png") == "" and TM.role_of("Bricks076_2K-JPG.usdc") == ""


def test_other_styles_any_case_and_separator():
    got = TM.recognise(OTHERS)
    assert got["colour"] == "Wood Floor BaseColor.PNG"                  # .png before .exr
    assert got["normal_gl"] == "wood floor - Normal.png" and got["height"] == "WOOD_FLOOR_HEIGHT.TIF"
    assert got["metal"] == "wood.floor.metallic.jpeg" and got["gloss"] == "wood_floor_gloss.jpg"
    assert "readme.txt" not in got.values()


def test_several_resolutions_take_the_one_nearest_2k():
    files = ["a_diff_1k.jpg", "a_diff_4k.jpg", "a_diff_2k.jpg", "a_diff_8k.jpg", "a_rough_1k.jpg", "a_rough_4k.jpg"]
    got = TM.recognise(files)
    assert got["colour"] == "a_diff_2k.jpg" and got["rough"] == "a_rough_1k.jpg"
    assert TM.recognise(["b_diff_1k.jpg", "b_diff_3k.jpg"])["colour"] == "b_diff_3k.jpg"   # equally near: the larger
    assert TM.recognise(files, want=1)["colour"] == "a_diff_1k.jpg"
    assert TM.resolution_of("Bricks076_2K-JPG_Color.jpg") == 2


def test_a_folder_of_several_textures_is_noticed():
    assert TM.several_sets(["a_diff_2k.jpg", "b_diff_2k.jpg"])
    assert not TM.several_sets(POLY_HAVEN) and not TM.several_sets(AMBIENTCG)
    assert not TM.several_sets(["a_diff_1k.jpg", "a_diff_2k.jpg"])


def test_what_is_usable():
    assert TM.usable(TM.recognise(POLY_HAVEN)) == ""
    assert "no colour" in TM.usable(TM.recognise(["x_rough.jpg"]))
    assert "No texture" in TM.usable({})


@pytest.mark.parametrize("name,size", [("planks 2m", 2.0), ("tiles_50x50cm", 0.5), ("Plate 1200 mm", 1.2),
                                       ("Bricks 200 cm", 2.0), ("floor_1,5m", 1.5), ("Bricks076_2K-JPG", 1.0),
                                       ("rough_concrete_01", 1.0), ("2k", 1.0), ("metal 5000m", 1.0),
                                       ("01mm", 1.0)])
def test_real_size_guessed_from_the_folders_name(name, size):
    assert TM.guess_size(name) == pytest.approx(size)


def test_readable_names():
    assert TM.material_name("/x/Bricks076_2K-JPG") == "Bricks076"
    assert TM.material_name("C:\\tex\\rough_concrete_01\\") == "Rough concrete 01"
    assert TM.material_name("rough_concrete_diff_2k.jpg") == "Rough concrete"
    assert TM.material_name("") == "Texture"


def test_folder_files_reads_one_level_of_sub_folders(tmp_path):
    (tmp_path / "a_diff_2k.jpg").write_bytes(b"x")
    (tmp_path / "maps").mkdir()
    (tmp_path / "maps" / "a_rough_2k.jpg").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("x")
    names = sorted(p.replace(str(tmp_path), "") for p in TM.folder_files(str(tmp_path)))
    assert len(names) == 2 and names[0].endswith("a_diff_2k.jpg")
    assert TM.folder_files(str(tmp_path / "nothing")) == []
