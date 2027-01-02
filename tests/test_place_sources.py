"""Both map services on loopback. Nothing goes to the internet, including DNS."""

SECS = 24      # until a run has recorded it (task 1022)
from dataclasses import replace
import json
import time

import pytest

from test_map_region import field, packed
from test_place_fetch import app, only_here, srv, fetch, scene, SQ, SV
from fresing_render.blender import place_fetch as F, place_sources as S
from fresing_render.core import map_region as R, place_store as P


def tile():
    # A road all the way across the tile, including the overlap at each end.
    line = packed(9, 19, 4096, 10, 8232, 0)
    road = field(2, packed(0, 0)) + field(3, 2) + field(4, line)
    return field(3, field(15, 2) + field(1, b"transportation") + field(2, road) +
                 field(3, b"class") + field(4, field(1, b"minor")) + field(5, 4096))


@pytest.fixture
def public(srv, monkeypatch):
    bases = dict(srv.servers(), map_tiles=srv.url + "/backup/", region=srv.url + "/extract/")
    for key, base in bases.items():
        monkeypatch.setitem(P.BY_KEY, key, replace(P.BY_KEY[key], base=base))
    monkeypatch.setattr(F, "policy", lambda: P.Policy("ask"))
    old = srv._do

    def serve(h, body):
        if h.path == "/backup/planet":
            return srv.send(h, 200, json.dumps({"tiles": [bases["map_tiles"] + "{z}/{x}/{y}.pbf"]}).encode())
        if h.path.startswith("/backup/"):
            return srv.send(h, 200, tile())
        return old(h, body)
    srv._do = serve
    return srv


@pytest.mark.parametrize("failure", ["drop", "hang", "cut", ("code", 429), ("code", 504),
                                     ("raw", SV.elements(remark="runtime error: timed out"))])
def test_simpler_map(public, failure, monkeypatch):
    monkeypatch.setattr(S, "SECONDS", 0.35)
    public.play["map"] = [failure] * 4
    q = S.question(SQ, P.KEYS)
    assert q["ask"] and "map_tiles" in {r["key"] for r in q["rows"]} and not public.seen
    S.agree(P.KEYS)
    t = time.monotonic()
    j = fetch()
    assert time.monotonic() - t < 10
    assert j.state == "done" and "Simpler" in j.note, (j.error, j.asked)
    assert j.kept.map.of("road") and j.kept.make().terrain
    assert "OpenMapTiles" in str(F.credits(scene()))
    assert S.SIMPLE in P.load(j.folder).notes


def test_private_server_never_uses_backup(srv):
    srv.play["map"] = ["drop"]
    assert fetch().state == "failed"
    assert not srv.paths("backup") and not srv.paths("extract")


def test_old_yes_is_no_yes_to_the_backup(public):
    F.agree()
    assert S.question(SQ, P.KEYS)["ask"]
    public.play["map"] = ["drop"]
    assert fetch().state == "failed" and not public.paths("backup")


def test_subsquare_needs_no_map_request(public):
    S.agree(P.KEYS)
    assert fetch(("map",), P.Square.of(SQ.lat, SQ.lon, 1500)).state == "done"
    F._PARTS.clear()
    public.play["map"] = ["drop"]
    j = fetch(("map",))
    assert j.state == "done" and not j.asked and j.kept.map.things


def test_retry_keeps_first_piece(public):
    F.agree()
    public.play["map"] = ["good", "drop"]
    big = P.Square.of(SQ.lat, SQ.lon, 3000)
    assert fetch(("map",), big).state == "failed"
    assert len(public.paths("map")) == 2
    j = fetch(("map",), big)
    assert j.state == "done" and len(j.asked) == 3, (j.error, j.asked)
    assert j.kept.map.things


def test_oldest_first_and_no_project_files(tmp_path, monkeypatch):
    keep = tmp_path / "own_place"
    keep.mkdir()
    project = keep / "map.json.gz"
    project.write_bytes(b"untouched")
    monkeypatch.setattr(R, "CACHE_BYTES", 35)
    for i in range(3):
        R.save_square(tmp_path / "squares", (i, 1, i+1, 2), bytes([i]) * 50)
    assert [p.name for p in (tmp_path / "squares").iterdir()] == ["full_2_1_3_2.gz"]
    assert project.read_bytes() == b"untouched"


def test_region_consent_size_offline_delete(public, tmp_path, monkeypatch):
    import bpy
    from test_map_region import example
    from fresing_render.blender import ops_real_place as op
    sq = P.Square.of(52, 4, 200)
    op.set_square(scene(), sq)
    base = public.url + "/extract/"
    body = example(tmp_path / "harbour.pbf").read_bytes()
    geometry = {"type": "MultiPolygon", "coordinates": [[[[3, 51], [5, 51], [5, 53], [3, 53], [3, 51]]]]}
    props = dict(name="Test island", parent="nl", urls={"pbf": base + "nl/island-latest.osm.pbf"})
    index = dict(features=[dict(geometry=geometry, properties=props)])
    ranges = []

    def respond(h, data):
        if h.path.endswith("index-v1.json"):
            return public.send(h, 200, json.dumps(index).encode())
        a, b = map(int, h.headers["Range"][6:].split("-"))
        ranges.append((a, b))
        return public.send(h, 206, body[a:b+1], {"Content-Range": f"bytes {a}-{b}/{len(body)}", "ETag": '"today"'})

    public._do = respond
    monkeypatch.setattr(S, "_CHUNK", 100)
    assert bpy.ops.fresing.map_region(action="find") == {"FINISHED"}
    j = F.job()
    assert j.wait() == "done", j.error
    assert ranges == [(0, 0)] and S._OFFER[sq.key]["size"] == len(body)
    assert bpy.ops.fresing.map_region(action="get", key=sq.key) == {"FINISHED"}
    j = F.job()
    assert j.wait() == "done", j.error
    db, = S.root().glob("*.db")
    assert R.covers(db, sq.box()) and not R.covers(db, SQ.box())
    monkeypatch.setattr(F, "_online", lambda: False)
    j = S.local(scene(), sq, None)
    assert j.wait() == "done" and not j.asked, j.error
    assert len(j.kept.map.of("water")[0].rings) == 2
    assert bpy.ops.fresing.map_region(action="delete", key=db.stem) == {"FINISHED"}
    assert not db.exists() and P.load(j.folder).map.of("road")


def test_options_stay_live_while_the_map_is_busy(srv, monkeypatch):
    from unittest.mock import MagicMock
    import bpy
    from fresing_render.blender import ops_real_place as op, ui_real_place as page
    op.set_square(scene(), SQ)
    srv.play["map"] = ["hang"]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.seen)
    try:
        assert j.running
        layout = MagicMock()
        layout.enabled = True
        page._make(layout, bpy.context, MagicMock(), scene().fresing.maker, {"sure": []}, op.test_kept(),
                   True, False, F.busy())
        assert layout.enabled and not layout.row.return_value.enabled
        assert "place_country" in [a.args[1] for a in layout.prop.call_args_list]
    finally:
        F.cancel()
        j.wait()


def test_both_services_fail_without_saving_a_partial_square(public):
    public._do = lambda h, body: public.send(h, 504)
    S.agree(P.KEYS)
    j = fetch(("map",))
    assert j.state == "failed" and "From files" in j.error
    assert not list(R.squares(S.root() / "squares", SQ.box()))


def test_dutch_roofs_match_with_a_region_instead_of_the_map_server(public, tmp_path, monkeypatch):
    from test_map_region import blob, delta
    sq = public.polder()
    for key, base in public.servers().items():
        monkeypatch.setitem(P.BY_KEY, key, replace(P.BY_KEY[key], base=base))
    want = P.wants(sq, F.policy())
    S.agree(want)
    # Write the invented village as a normal PBF with individual nodes, including the ref:bag links.
    strings = {"": 0}
    nodes, ways = [], []
    for a in json.loads(public.map)["elements"]:
        tags = a.get("tags", {})
        keys = packed(*(strings.setdefault(k, len(strings)) for k in tags))
        vals = packed(*(strings.setdefault(v, len(strings)) for v in tags.values()))
        body = field(2, keys) + field(3, vals)
        if a["type"] == "node":
            coords = field(8, round(a["lat"] * 1e7) * 2) + field(9, round(a["lon"] * 1e7) * 2)
            nodes.append(field(1, field(1, a["id"] * 2) + body + coords))
        else:
            ways.append(field(3, field(1, a["id"]) + body + field(8, delta(a["nodes"]))))
    table = b"".join(field(1, text.encode()) for text in strings)
    pbf = tmp_path / "village.pbf"
    data = field(1, table) + field(2, b"".join(nodes)) + field(2, b"".join(ways))
    pbf.write_bytes(blob(b"OSMHeader", field(4, b"OsmSchema-V0.6")) + blob(b"OSMData", data))
    S.root().mkdir(exist_ok=True)
    R.build(pbf, S.root() / "village.db")
    local = fetch(want, sq)
    assert local.state == "done" and not public.paths("map") and public.paths("nl_roofs"), local.error
    measured = P.load(local.folder).make().counts
    assert measured["roofs"] == measured["buildings"] > 5
    usual = fetch(want, sq, again=True)
    assert usual.state == "done" and public.paths("map"), usual.error
    assert usual.kept.make().counts["roofs"] == measured["roofs"]
