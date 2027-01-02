"""Small public-format files made here. No downloads."""

SECS = 4      # until a run has recorded it (task 1022)
import struct
import zlib

import pytest

from fresing_render.core import mapdata, place_store as P


def var(i):
    i &= (1 << 64) - 1
    return bytes([128 | (i & 127)]) + var(i >> 7) if i >= 128 else bytes([i])


def packed(*a):
    return b"".join(map(var, a))


def field(n, v):
    if isinstance(v, int):
        return packed(n * 8, v)
    return packed(n * 8 + 2, len(v)) + v


def delta(values):
    return packed(*[(i - j) * 2 if i >= j else (j - i) * 2 - 1 for i, j in zip(values, [0] + values)])


def blob(kind, raw):
    data = field(2, len(raw)) + field(3, zlib.compress(raw))
    header = field(1, kind) + field(3, len(data))
    return struct.pack(">I", len(header)) + header + data


def example(path):
    strings = ["", "type", "multipolygon", "natural", "water", "outer", "inner", "building", "yes",
               "roof:shape", "gabled", "highway", "service", "tree"]
    table = b"".join(field(1, s.encode()) for s in strings)
    xy = [(-50, -50), (-50, 50), (50, 50), (50, -50), (-10, -10), (-10, 10), (10, 10), (10, -10),
          (90, 80), (90, 85), (85, 85), (0, -400), (0, 400), (5, 0), (500, 500)]
    # Point 12 is a tree outside the square, needed only to draw the crossing road.
    tags = [0] * 11 + [3, 13, 0, 0, 3, 13, 0, 3, 13, 0]
    nodes = field(1, delta(list(range(1, 16)))) + field(8, delta([520000000 + y * 100 for y, x in xy])) + \
        field(9, delta([40000000 + x * 100 for y, x in xy])) + field(10, packed(*tags))
    group = field(2, nodes)
    for i, refs, keys, vals in [(1, [1, 2, 3, 4, 1], [], []), (2, [5, 6, 7, 8, 5], [], []),
                                 (3, [9, 10, 11, 9], [7, 9], [8, 10]), (4, [12, 13], [11], [12])]:
        group += field(3, field(1, i) + field(2, packed(*keys)) + field(3, packed(*vals)) + field(8, delta(refs)))
    group += field(4, field(1, 9) + field(2, packed(1, 3)) + field(3, packed(2, 4)) +
                   field(8, packed(5, 6)) + field(9, delta([1, 2])) + field(10, packed(1, 1)))
    path.write_bytes(blob(b"OSMHeader", field(4, b"OsmSchema-V0.6") + field(4, b"DenseNodes")) +
                     blob(b"OSMData", field(1, table) + field(2, group)))
    return path


def test_from_files_pbf(tmp_path):
    sq = P.Square.of(52, 4, 200)
    path = example(tmp_path / "harbour.osm.pbf")
    gots, k = P.from_files(sq, path)
    assert len(k.map.of("water")[0].rings) == 2
    assert k.map.of("building")[0].tags["roof:shape"] == "gabled"
    assert len(k.map.of("tree")) == 1
    assert k.map.of("road")[0].nodes == (12, 13)
    P.write(str(tmp_path / "kept"), sq, gots)
    assert P.load(str(tmp_path / "kept")).map.counts() == k.map.counts()


def test_interrupted_or_broken_replacement_keeps_the_region(tmp_path):
    from fresing_render.core import map_region as R
    path = example(tmp_path / "harbour.pbf")
    db = tmp_path / "kept.db"
    R.build(path, db)
    before = db.read_bytes()

    def cancel(share):
        raise InterruptedError

    with pytest.raises(InterruptedError):
        R.build(path, db, cancel)
    assert db.read_bytes() == before
    for damage in (b"", path.read_bytes()[:-2], b"not a region"):
        path.write_bytes(damage)
        with pytest.raises(mapdata.MapError):
            R.build(path, db)
        assert db.read_bytes() == before
    with pytest.raises(mapdata.MapError, match="somewhere else"):
        R.cut(db, (30, 2, 31, 3))
    assert set(tmp_path.iterdir()) == {path, db}


def test_simpler_map_clips_the_tile_buffer_and_keeps_the_island():
    from fresing_render.core import map_pbf, map_region
    # Positive outer winding in screen coordinates, negative inner winding.
    cmds = packed(9, 19, 19, 26, 240, 0, 0, 240, 239, 0, 15,
                  9, 80, 159, 26, 0, 80, 80, 0, 0, 79, 15)
    feature = field(3, 3) + field(4, cmds)
    layer = field(15, 2) + field(1, b"water") + field(2, feature) + field(5, 100)
    objects = []
    map_pbf.tile(field(3, layer), 14, 8192, 8192, objects)
    water, = mapdata.read(map_region.encode(objects)).of("water")
    assert len(water.rings) == 2
    assert min(water.rings[0][:, 1]) == 0 and max(water.rings[0][:, 1]) == 360 / 16384
    with pytest.raises(mapdata.MapError):
        map_pbf.tile(b"broken", 14, 0, 0, [])


def test_no_region_across_the_border_or_through_a_hole():
    from fresing_render.core import map_region as R
    geometry = {"type": "Polygon", "coordinates": [
        [[1, 1], [1, 9], [9, 9], [9, 1], [1, 1]], [[3, 3], [3, 4], [4, 4], [4, 3], [3, 3]]]}
    assert R.includes(geometry, (6, 6, 7, 7))
    assert not R.includes(geometry, (6, 6, 7, 10))
    assert not R.includes(geometry, (2, 2, 5, 5))


def test_cached_square_keeps_only_the_geometry_of_the_distant_tree(tmp_path):
    from fresing_render.core import map_region as R
    path = example(tmp_path / "harbour.pbf")
    large = R.from_file(path, P.Square.of(52, 4, 1500).box())
    assert len(mapdata.read(large).of("tree")) == 3
    small = mapdata.read(R.subset(large, P.Square.of(52, 4, 200).box()))
    assert small.of("road")[0].nodes == (12, 13)
    assert len(small.of("tree")) == 1
