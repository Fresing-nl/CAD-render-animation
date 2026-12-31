"""Run from this directory with the project's bpy Python."""
from pathlib import Path
import json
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
    assert max(abs(value / target - 1) for value, target in rows[0]["sizes"].values()) <= .02
    from PIL import Image
    for shot in ("whole", "detail", "second", "macro", "clay"):
        path = HERE / f"{name}-{shot}.jpg"
        assert path.stat().st_size < 300000
        with Image.open(path) as im:
            assert im.width == 1600
            assert im.convert("L").getextrema()[1] - im.convert("L").getextrema()[0] > 45
