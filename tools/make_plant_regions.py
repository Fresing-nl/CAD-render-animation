"""Makes ``fresing_render/data/plant_regions.npz`` (task 0818a): which ecoregion each little field of the earth lies in,
from RESOLVE Ecoregions 2017 – what ``core/plant_regions.py`` reads to say which plants grow at a place.

    # the source (150 MB): https://storage.googleapis.com/teow2016/Ecoregions2017.zip, unpacked into an empty folder
    ~/venv/bin/python -I tools/make_plant_regions.py <the folder with Ecoregions2017.shp>          # writes the file
    ~/venv/bin/python tools/make_plant_regions.py --table                              # writes tasks/0818/REGIONS.md

**Source and licence:** Ecoregions2017 © Resolve, CC BY 4.0 – the licence stands in the dataset itself (the field
LICENSE of every one of its 847 records; this maker checks it). Dinerstein et al. 2017, "An Ecoregion-Based Approach to
Protecting Half the Terrestrial Realm", BioScience 67(6), https://doi.org/10.1093/biosci/bix014. Changed by us: the
outlines are turned into fields of ``STEP`` degrees, lakes get the land round them.

The file: ``grid`` (rows from the south, columns from 180 W; the number of a row of the table, 0 = sea; every row is kept
as its difference from the one below, which packs well), ``ids`` / ``biomes`` / ``realms`` / ``names`` = the table.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

STEP = 0.05                       # degrees: a field is about 5.5 km high
SEA_KM2 = 150_000.0               # water that hangs together is sea from this size (the Baltic, the Caspian – no lake)
OUT = Path(__file__).resolve().parents[1] / "fresing_render" / "data" / "plant_regions.npz"
REALMS = ("", "Afrotropic", "Antarctica", "Australasia", "Indomalayan", "Nearctic", "Neotropic", "Oceania", "Palearctic")


def table(dbf: Path) -> list:
    """[(number, name, biome, realm)] of the records, in their order."""
    data = dbf.read_bytes()
    count, head, size = struct.unpack("<IHH", data[4:12])
    fields, at = [], 32
    while data[at] != 0x0D:
        fields.append((data[at:at + 11].split(b"\0")[0].decode("ascii"), data[at + 16]))
        at += 32
    out = []
    for i in range(count):
        rec, row, p = data[head + i * size:head + (i + 1) * size], {}, 1
        for name, wide in fields:
            row[name] = rec[p:p + wide].decode("cp1252", "replace").strip()
            p += wide
        if row["LICENSE"] != "CC-BY 4.0":
            raise SystemExit(f"Record {i + 1} is not marked CC-BY 4.0 but '{row['LICENSE']}': check the licence first")
        realm = row["REALM"] if row["REALM"] in REALMS else ""
        out.append((int(row["ECO_ID"]), row["ECO_NAME"], int(float(row["BIOME_NUM"])), realm))
    return out


def shapes(shp: Path):
    """Each record's rings: (its points n x 2, the ring's number of each point)."""
    data = np.memmap(shp, np.uint8, "r")
    at = 100
    while at < len(data):
        _no, words = struct.unpack(">II", data[at:at + 8].tobytes())
        body = data[at + 8:at + 8 + 2 * words]
        at += 8 + 2 * words
        if struct.unpack("<I", body[:4].tobytes())[0] != 5:
            yield np.zeros((0, 2)), np.zeros(0, int)
            continue
        parts, points = struct.unpack("<II", body[36:44].tobytes())
        first = np.frombuffer(body[44:44 + 4 * parts].tobytes(), "<i4")
        xy = np.frombuffer(body[44 + 4 * parts:44 + 4 * parts + 16 * points].tobytes(), "<f8").reshape(-1, 2)
        yield xy, np.repeat(np.arange(parts), np.diff(np.append(first, points)))


def fill(grid, xy, ring, number: int) -> None:
    """Every field whose middle lies inside the rings gets ``number`` (even-odd, line by line); a ring too small to hold
    a middle (an atoll) marks the field it lies in."""
    rows, cols = grid.shape
    x, y = (xy[:, 0] + 180.0) / STEP - 0.5, (xy[:, 1] + 90.0) / STEP - 0.5      # in fields, middles at whole numbers
    same = ring[1:] == ring[:-1]
    x0, y0, x1, y1 = x[:-1][same], y[:-1][same], x[1:][same], y[1:][same]
    lo, hi = np.ceil(np.minimum(y0, y1)), np.ceil(np.maximum(y0, y1))           # lines crossed: lo … hi - 1
    k = np.flatnonzero(hi > lo)
    n = (hi - lo)[k].astype(int)
    e = np.repeat(k, n)
    line = lo[e] + (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
    cross = x0[e] + (line - y0[e]) * (x1[e] - x0[e]) / (y1[e] - y0[e])
    order = np.lexsort((cross, line))
    line, cross = line[order].astype(int), cross[order]
    a, b = np.clip(np.ceil(cross[::2]).astype(int), 0, cols), np.clip(np.ceil(cross[1::2]).astype(int), 0, cols)
    r = line[::2]
    ok = (b > a) & (r >= 0) & (r < rows)
    if ok.any():
        r0, r1 = int(r[ok].min()), int(r[ok].max()) + 1
        d = np.zeros((r1 - r0, cols + 1), np.int32)
        np.add.at(d, (r[ok] - r0, a[ok]), 1)
        np.add.at(d, (r[ok] - r0, b[ok]), -1)
        part = grid[r0:r1]
        part[np.cumsum(d, 1)[:, :cols] > 0] = number
    first = np.flatnonzero(np.concatenate([[True], ring[1:] != ring[:-1]]))
    small = (np.maximum.reduceat(x, first) - np.minimum.reduceat(x, first) < 4.0) \
        & (np.maximum.reduceat(y, first) - np.minimum.reduceat(y, first) < 4.0)
    cx = np.clip(np.rint(np.add.reduceat(x, first) / np.diff(np.append(first, len(x)))), 0, cols - 1).astype(int)[small]
    cy = np.clip(np.rint(np.add.reduceat(y, first) / np.diff(np.append(first, len(x)))), 0, rows - 1).astype(int)[small]
    for r, c in zip(cy, cx):                                 # nothing of it on the grid yet: the field in its middle
        if not grid[max(r - 2, 0):r + 3, max(c - 2, 0):c + 3].any():
            grid[r, c] = number


def water(grid) -> np.ndarray:
    """Which fields of water are sea: water that hangs together over more than ``SEA_KM2`` (runs of each line joined)."""
    rows, cols = grid.shape
    starts, ends, line = [], [], []
    for r in range(rows):
        d = np.diff(np.concatenate([[0], (grid[r] == 0).astype(np.int8), [0]]))
        s = np.flatnonzero(d == 1)
        starts.append(s)
        ends.append(np.flatnonzero(d == -1))
        line.append(np.full(len(s), r))
    base = np.cumsum([0] + [len(s) for s in starts])
    up = np.arange(base[-1])

    def find(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    def join(i, j):
        i, j = find(i), find(j)
        up[max(i, j)] = min(i, j)
    for r in range(rows):
        s, e = starts[r], ends[r]
        if len(s) > 1 and s[0] == 0 and e[-1] == cols:       # round the date line
            join(base[r], base[r] + len(s) - 1)
        if r:
            i = j = 0
            while i < len(s) and j < len(starts[r - 1]):
                if s[i] < ends[r - 1][j] and starts[r - 1][j] < e[i]:
                    join(base[r] + i, base[r - 1] + j)
                if e[i] < ends[r - 1][j]:
                    i += 1
                else:
                    j += 1
    root = np.array([find(i) for i in range(base[-1])])
    S, E, L = np.concatenate(starts), np.concatenate(ends), np.concatenate(line)
    km2 = (E - S) * (STEP * 111.2) ** 2 * np.cos(np.radians((L + 0.5) * STEP - 90.0))
    total = np.bincount(root, km2, len(root))
    sea = np.zeros(grid.shape, bool)
    for s, e, r, big in zip(S, E, L, total[root] > SEA_KM2):
        if big:
            sea[r, s:e] = True
    return sea


def main(folder: Path) -> None:
    rows = table(folder / "Ecoregions2017.dbf")
    grid = np.zeros((int(round(180 / STEP)), int(round(360 / STEP))), np.uint16)
    for i, (xy, ring) in enumerate(shapes(folder / "Ecoregions2017.shp")):
        if len(xy):
            fill(grid, xy, ring, i + 1)
    lake = (grid == 0) & ~water(grid)
    while lake.any():                                        # a lake gets the land round it, field by field inwards
        near = np.zeros_like(grid)
        for axis, by in ((1, 1), (1, -1), (0, 1), (0, -1)):
            near = np.where(near == 0, np.roll(grid, by, axis), near)
        hit = lake & (near > 0)
        if not hit.any():
            break
        grid[hit] = near[hit]
        lake &= ~hit
    packed = grid.copy()
    packed[1:] = grid[1:] ^ grid[:-1]
    names = "\n".join(r[1] for r in rows).encode("utf-8")
    np.savez_compressed(OUT, step=np.float64(STEP), low=(packed & 255).astype(np.uint8), high=(packed >> 8).astype(np.uint8),
                        ids=np.array([r[0] for r in rows], np.uint16), biomes=np.array([r[2] for r in rows], np.uint8),
                        realms=np.array([REALMS.index(r[3]) for r in rows], np.uint8), names=np.frombuffer(names, np.uint8))
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.2f} MB, {len(rows)} ecoregions, {(grid > 0).mean():.1%} land")


def write_table() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from fresing_render.core import plant_regions as R
    out = Path(__file__).resolve().parents[1] / "tasks" / "0818" / "REGIONS.md"
    out.write_text(R.table_text(), encoding="utf-8")
    print(f"{out}: {len(R.REGIONS)} regions")


if __name__ == "__main__":
    if sys.argv[1:] == ["--table"]:
        write_table()
    elif len(sys.argv) == 2:
        main(Path(sys.argv[1]))
    else:
        raise SystemExit(__doc__)
