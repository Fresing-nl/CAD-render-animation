"""Prepare the three public STEP examples for instant use. Run with the test venv."""
import json
from pathlib import Path
import tempfile

import numpy as np


def prepare(name, source):
    dest = Path(__file__).resolve().parents[1] / "fresing_render/data/samples" / name
    dest.mkdir(exist_ok=True, parents=True)
    data = json.loads((source / "tree.json").read_text())
    for key in ("source_mtime", "source_size", "stats"):
        data.pop(key, None)
    data["source"] = ""
    (dest / "tree.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    with np.load(source / "meshes.npz") as arrays:
        np.savez_compressed(dest / "meshes.npz", **arrays)


if __name__ == "__main__":
    import sys
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from fresing_render.importer.step_reader import read_step
    for kind in ("car", "truck", "crane_a"):
        with tempfile.TemporaryDirectory() as folder:
            read_step(str(root / f"fresing_render/data/test_{kind}.step"), folder, "draft", workers=0)
            prepare(kind, Path(folder))
