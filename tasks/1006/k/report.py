"""Decode the final PNGs. Keep both time series so any reported median can be checked."""
from pathlib import Path
from statistics import median
import json
import sys

import numpy as np
from PIL import Image


def delta(a, b):
    with Image.open(a) as source, Image.open(b) as result:
        assert source.size == result.size == (96, 54)
        diff = abs(np.asarray(source.convert("RGBA"), dtype=int) - np.asarray(result.convert("RGBA"), dtype=int))
    return int(diff.max()), int(diff.any(axis=2).sum())


def read(folder):
    for path in sorted(folder.glob("*-plain.json")):
        stem = path.stem.removesuffix("-plain")
        base = json.loads(path.read_text())
        preferred = "swap" if path.with_name(stem + "-swap.json").exists() else "blocks"
        for mode in (preferred, "nodes", "collection"):
            other = path.with_name(stem + "-" + mode + ".json")
            if not other.exists():
                continue
            trial = json.loads(other.read_text())
            assert base["n"] == trial["n"] and base["stop"] == trial["stop"]
            for record in (base, trial):
                assert len(record["times"]) == len(record["engine"]) == 6
                assert all(0 < c <= t for t, c in zip(record["times"], record["engine"]))
            frames = base.get("frames", list(range(14, 20)))
            assert frames == trial.get("frames", list(range(14, 20)))
            changes = [delta(folder / f"{stem}-plain-{f}.png", folder / f"{stem}-{mode}-{f}.png") for f in frames]
            yield dict(before=base, after=trial, max_delta=[d for d, _ in changes],
                       changed_pixels=[n for _, n in changes])


def metrics(r):
    return [r["times"][0]+r["prep"], median(r["times"][1:]), r["rss"], median(r["engine"][1:]),
            median(t-e for t, e in zip(r["times"][1:], r["engine"][1:]))]


def line(pair):
    a, b = pair["before"], pair["after"]
    vals = [f'{t:.{p}f} → {u:.{p}f}' for p, t, u in zip((2, 3, 0, 3, 3), metrics(a), metrics(b))]
    return (f'| {a["stop"]} | {a["n"]} | {max(pair["max_delta"])} | {sum(pair["changed_pixels"])} | '
            + ' | '.join(vals) + f' | {b["prep"]:.2f} |')


if __name__ == "__main__":
    pairs = sorted(read(Path(sys.argv[1])), key=lambda p: (p["after"]["mode"], p["before"]["stop"], p["before"]["n"]))
    for pair in pairs:
        print(pair["after"]["mode"], line(pair))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text("[\n" + ",\n".join(map(json.dumps, pairs)) + "\n]\n")
