"""Task 0364 (assets pack P12): an output never carries a full-size pack file – in the 3D page a pack 360° photo is
sent at most 2,048 px wide and a pack look is baked at most 1,024 px per 0.2 m, whatever the export asks. Pictures of
other makers (CC0) and the user's own are not capped.
"""

from __future__ import annotations

import hashlib
import os
import struct

import numpy as np
import pytest

from fresing_render.core import assets_caps as C


# ---------------------------------------------------------------------------
# the rule, no Blender
# ---------------------------------------------------------------------------

def test_the_caps():
    assert C.pack_cap(True, 4096, "photo") == 2048 and C.pack_cap(True, 2048, "photo") == 2048
    assert C.pack_cap(True, 1024, "photo") == 1024 and C.pack_cap(True, 512, "photo") == 512
    assert C.pack_cap(True, 2048, "look") == 1024 and C.pack_cap(True, 1024, "look") == 1024
    assert C.pack_cap(True, 512, "look") == 512


def test_what_is_not_the_pack_keeps_its_size():
    for kind in ("photo", "look"):
        assert C.pack_cap(False, 4096, kind) == 4096 and not C.lowered(False, 4096, kind)
    assert C.lowered(True, 4096, "photo") and C.lowered(True, 2048, "look")
    assert not C.lowered(True, 2048, "photo") and not C.lowered(True, 1024, "look")


def test_the_grey_line():
    assert C.line(False, False) == ""
    assert C.line(True, False) == "Fresing assets pack: the 360° photo is sent at 2,048 px (licence)"
    assert "1,024 px per 0.2 m" in C.line(False, True)
    both = C.line(True, True)
    assert "360° photo" in both and "looks" in both and both.endswith("(licence)")


# ---------------------------------------------------------------------------
# the export, Blender as a Python module
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import assets, assets_looks, logic, materials, web3d, web3d_env  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
LOOKS = ("paint_satin", "cast_iron", "knurl_diamond")


@pytest.fixture(scope="module", autouse=True)
def addon():
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def pack(monkeypatch, tmp_path):
    folder = str(tmp_path / "pack" / ap.FOLDER)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tp.make(folder, tp.VERSIONS[0])
    monkeypatch.setitem(assets.SWITCH, "read", None)
    monkeypatch.setenv(ap.ENV, folder)
    assets.forget()
    assets_looks.forget()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets._set_source("pack", assets.registry().version)
    yield folder
    assets.forget()
    assets_looks.forget()


def jpeg_width(data: bytes) -> int:
    i = 2
    while i < len(data):
        marker = data[i + 1]
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        if marker in (0xC0, 0xC1, 0xC2):
            return struct.unpack(">H", data[i + 7:i + 9])[0]
        i += 2 + length
    raise AssertionError("no size in the picture")


def photo(name: str, width: int, pack_item: bool):
    img = bpy.data.images.new(name, width, width // 2, alpha=True, float_buffer=True)
    img.pixels.foreach_set(np.full(width * (width // 2) * 4, 0.5, dtype=np.float32))
    if pack_item:
        img[assets.STAMP] = {"id": "hdri:big", "pack": "fresing", "version": "1.0.0"}
    return img


@pytest.mark.parametrize("quality,asked", [("BEST", 4096), ("BALANCED", 2048)])
def test_a_pack_photo_is_sent_at_2048_at_most(pack, monkeypatch, quality, asked):
    sc = bpy.context.scene
    ch = {"quality": quality, "sky": True}
    widths = {}
    for pack_item in (True, False):
        img = photo(f"big{pack_item}", 4096, pack_item)
        monkeypatch.setattr(web3d_env, "light_picture", lambda scene, c, img=img: (img, 0.0, True))
        _block, pictures = web3d_env.sky_block(sc, ch)
        mime, data = pictures["photo"]
        assert mime == "image/jpeg"
        widths[pack_item] = jpeg_width(data)
    assert widths[True] == 2048                      # the pack's photo, whatever the export asks
    assert widths[False] == asked                    # a CC0 / own photo keeps the size the quality asks


def test_a_pack_photo_in_the_window_line(pack, monkeypatch):
    from types import SimpleNamespace
    big = photo("big", 4096, True)
    sc = SimpleNamespace(fresing=SimpleNamespace(background="HDRI", hdri_path="fresing:big"))
    monkeypatch.setattr(assets, "own_copy", lambda scene, key: big if key == "hdri:big" else None)
    assert "360° photo is sent at 2,048 px" in web3d_env.caps_line(sc, {"quality": "BEST"}, 512)
    assert web3d_env.caps_line(sc, {"quality": "BALANCED"}, 512) == ""      # 2,048 asked: nothing was lowered
    assert web3d_env.caps_line(sc, {"quality": "BEST", "sky": False}, 512) == ""
    assert web3d_env.caps_line(sc, {"quality": "BEST", "sky_source": "TIME"}, 512) == ""
    own = photo("own", 4096, False)
    monkeypatch.setattr(assets, "own_copy", lambda scene, key: own)
    assert web3d_env.caps_line(sc, {"quality": "BEST"}, 512) == ""          # not a pack photo: no line


def export(tmp_path, name, monkeypatch, size="2048"):
    """A crane with a pack look on each group, exported with the page's texture size; returns (the sizes the baker
    was asked for, the glb's document, its binary part, the job)."""
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    s = sc.fresing
    for g, mid in zip(s.groups, LOOKS * 4):
        g.material = mid
    logic.refresh_group_materials(sc)
    s.web3d.texture_size = size
    s.web3d.light = "LIVE"    # task 0742: not about light – as before
    asked = []
    real = web3d.Baker.tiles

    def spy(self, jobs, px, full=None, **kw):
        asked.append((px, [web3d.is_pack_material(j[1]) for j in jobs]))
        return real(self, jobs, px, full, **kw)

    monkeypatch.setattr(web3d.Baker, "tiles", spy)
    out = tmp_path / f"{name}.glb"
    assert bpy.ops.fresing.web3d_export(filepath=str(out)) == {"FINISHED"}
    doc, binary = core.read_glb(out.read_bytes())
    return asked, doc, binary


def test_pack_looks_are_baked_at_1024_at_most_and_no_pack_file_is_inside(pack, tmp_path, monkeypatch):
    asked, doc, binary = export(tmp_path, "pack", monkeypatch)
    probes = [a for a in asked if a[0] == web3d.PROBE]
    full = [a for a in asked if a[0] != web3d.PROBE]
    assert full and all(px <= 1024 for px, flags in full if all(flags))      # a pack look: at most 1,024 px
    assert max(px for px, _ in full) <= 1024 and probes
    # no embedded picture is a pack file, byte for byte
    hashes = set()
    for root, _d, files in os.walk(pack):
        for f in files:
            with open(os.path.join(root, f), "rb") as fh:
                hashes.add(hashlib.sha256(fh.read()).hexdigest())
    for im in doc["images"]:
        bv = doc["bufferViews"][im["bufferView"]]
        data = binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        assert hashlib.sha256(data).hexdigest() not in hashes
    assert "looks are baked at 1,024 px" in web3d_env.caps_line(bpy.context.scene, {"quality": "BALANCED"}, 2048)
    assert web3d_env.caps_line(bpy.context.scene, {"quality": "BALANCED"}, 1024) == ""


def test_without_the_pack_the_looks_keep_the_asked_size(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets.forget()
    assets_looks.forget()
    asked, _doc, _bin = export(tmp_path, "code", monkeypatch)
    assert any(px == 2048 for px, _ in asked)
    assert web3d_env.caps_line(bpy.context.scene, {"quality": "BEST"}, 2048) == ""
