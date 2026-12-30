"""0978d – dimensions, face direction and colour in files for the printer."""

import struct
import zipfile
from xml.etree import ElementTree

import numpy as np
import pytest

from fresing_render.core import print_files as files


# Right tetrahedron. Base 3 × 4 / 2 = 6 mm², height 6 mm, volume 6 × 6 / 3 = 12 mm³.
POINTS = np.array([(0, 0, 0), (3, 0, 0), (0, 4, 0), (0, 0, 6)], float)
FACES = np.array([(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])
SIZE = (3, 4, 6)


def test_colour_and_name_on_the_sheet():
    # Linear sRGB below the breakpoint, then a point where the power gives exactly 1/2.
    assert files.screen((0.001, 0.5**2.4, 1)) == pytest.approx((0.01292, 0.4725, 1))
    assert files.plain_name(" Block: left. ") == "Block_ left"


def test_3mf_places_both_pieces_in_mm_with_their_own_filaments(tmp_path):
    path = str(tmp_path / "plate.3mf")
    pieces = [("Left", POINTS, FACES, (1, 0, 0)), ("Right", POINTS + (10, 4, 1), FACES, (0, 0.5, 1))]
    files.write_3mf(path, pieces, dz=2)
    with zipfile.ZipFile(path) as archive:
        assert ElementTree.fromstring(archive.read("3D/3dmodel.model")).get("unit") == "millimeter"
    left, right = files.read_3mf(path)
    # Half of 255 rounds to 128 (80 in hex). Both pieces rise by 2 mm.
    assert (left[0], left[3], right[0], right[3]) == ("Left", "#FF0000FF", "Right", "#0080FFFF")
    np.testing.assert_allclose(left[1].min(0), (0, 0, 2))
    np.testing.assert_allclose(right[1].min(0), (10, 4, 3))
    np.testing.assert_allclose(right[1].max(0), (13, 8, 9))


def test_binary_stl_normals_are_unit_vectors_pointing_out(tmp_path):
    path = tmp_path / "block.stl"
    files.write_stl(str(path), POINTS, FACES)
    data = path.read_bytes()
    # 80-byte header, 4-byte face count, then 50 bytes per triangle. The base faces down.
    assert len(data) == 84 + 4 * 50
    assert struct.unpack_from("<I", data, 80) == (4,)
    assert struct.unpack_from("<3f", data, 84) == (0, 0, -1)


def test_a_missing_face_leaves_three_open_edges():
    assert files.check(POINTS, FACES[:0], SIZE, 12) == "it is empty"
    assert files.check(POINTS, FACES[1:], SIZE, 12) == "3 open edges"
    assert "two corners" in files.check(POINTS, np.vstack([FACES, (1, 1, 2)]), SIZE, 12)
    flat = POINTS.copy()
    flat[3] = (1, 1, 0)
    assert "inwards" in files.check(flat, FACES, (3, 4, 0), 0)


def test_volume_tolerance_has_a_fixed_floor_and_scales_with_the_piece():
    # At 12 mm³ the floor of 0.05 wins. At double scale (8 × 12) the limit is about 0.192.
    assert files.volume(POINTS, FACES) == pytest.approx(12)
    assert not files.check(POINTS, FACES, SIZE, 12.04)
    assert "volume" in files.check(POINTS, FACES, SIZE, 12.06)
    assert not files.check(POINTS * 2, FACES, (6, 8, 12), 96.18)
    assert "volume" in files.check(POINTS * 2, FACES, (6, 8, 12), 96.21)


def test_size_and_bed_limits_allow_two_hundredths_of_a_mm_per_axis():
    assert not files.check(POINTS, FACES, SIZE, 12, space=SIZE)
    assert "size" in files.check(POINTS, FACES, (3, 4.03, 6), 12)
    for dx in (-0.03, 0.03):
        assert "build space" in files.check(POINTS + (dx, 0, 0), FACES, SIZE, 12, space=SIZE)
