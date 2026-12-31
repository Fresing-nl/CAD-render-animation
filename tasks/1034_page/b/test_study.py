"""Run from this directory with the project's bpy Python."""

import json
from pathlib import Path

import pytest

HERE = Path(__file__).parent
NAMES = "radio gloves bag bike grill chair".split()


@pytest.mark.parametrize("name", NAMES)
def test_delivery(name):
    rows = json.loads((HERE / "cost.json").read_text())[name]
    assert len(rows) == 3
    for near, far in zip(rows, rows[1:]):
        assert near["triangles"] > far["triangles"] > 0
        assert near["bytes"] > far["bytes"] > 0
    assert max(abs(value / target - 1) for value, target in rows[0]["sizes"].values()) <= 0.02
    from PIL import Image

    for shot in ("whole", "detail", "second", "macro", "clay"):
        path = HERE / f"{name}-{shot}.jpg"
        assert path.stat().st_size < 300000
        with Image.open(path) as im:
            assert im.width == 1600
            assert im.convert("L").getextrema()[1] - im.convert("L").getextrema()[0] > 45


def test_clearance():
    from fold import sweep

    assert sweep(100) == {}


def test_bicycle():
    from mathutils.bvhtree import BVHTree

    from measure import build, evaluate

    build("bike")
    geo = list(evaluate())
    contacts = [v[:, 2].min() for k, v, _ in geo if k in ("Tyre", "Stand toe")]
    assert len(contacts) == 4 and max(abs(x) for x in contacts) < 0.01
    for name, v, f in geo:
        if name in ("Tyre", "Guard"):
            surface = BVHTree.FromPolygons(v, f)
            for k, w, g in geo:
                if k in (
                    "Drawn tube",
                    "Head",
                    "Lug",
                    "Lamp",
                    "Stand toe",
                    "Brake arm",
                    "Rack stay",
                    "Carrier",
                    "Post",
                    "Seat tube",
                    "Crank",
                    "Pedal",
                    "Bend",
                ):
                    assert not surface.overlap(BVHTree.FromPolygons(w, g)), (name, k)


def test_hanger():
    from measure import build, evaluate

    build("radio")
    data = list(evaluate())
    neck, head, seat = [next(v for k, v, _ in data if k == s) for s in ("Neck", "Stud", "Seat")]
    left, right = sorted([v for k, v, _ in data if k == "Ear"], key=lambda v: v[:, 0].min())
    assert head[:, 0].min() < left[:, 0].max() < neck[:, 0].min()
    assert neck[:, 0].max() < right[:, 0].min() < head[:, 0].max()
    assert abs(neck[:, 2].min() - seat[:, 2].max()) < 0.1
    assert head[:, 1].min() >= left[:, 1].max()


def test_rebuild():
    import bpy

    from measure import build, dimensions, evaluate

    data = json.loads((HERE / "cost.json").read_text())
    for name in NAMES:
        for lod, stats in enumerate(data[name]):
            build(name, lod)
            geo = list(evaluate())
            assert sum(len(f) for _, _, f in geo) == stats["triangles"]
            for key, (measured, ref) in dimensions(name, geo).items():
                assert abs(measured - stats["sizes"][key][0]) < 0.01
                if lod == 0:
                    assert abs(measured / ref - 1) < 0.02
            if lod == 1 and name in ("gloves", "bag", "bike"):
                assert bpy.data.images.get("Pebbled sample").packed_file


def test_page():
    import re

    from PIL import Image

    page = (HERE / "README.md").read_text()
    for path in re.findall(r"\]\((?!https?://)([^)#]+)", page):
        assert (HERE / path).exists(), path
    for path in HERE.glob("*.jpg"):
        assert path.stat().st_size < 300000, path
        with Image.open(path) as im:
            im.verify()
    for name in NAMES:
        for i in range(1, 4):
            sizes = [Image.open(HERE / f"{name}{part}{i}.jpg").size for part in ("", "-match", "-trace")]
            assert sizes[0] == sizes[1]
            assert sizes[2] == (sizes[0][0] * 2, sizes[0][1])
