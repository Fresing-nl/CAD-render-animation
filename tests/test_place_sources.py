"""Both map services on loopback. Nothing goes to the internet, including DNS."""

SECS = 21      # until a run has recorded it (task 1022)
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
    monkeypatch.setattr(S, "SECONDS", 0.35)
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
def test_simpler_map(public, failure):
    public.play["map"] = [failure] * 4
    q = S.question(SQ, P.KEYS)
    assert q["ask"] and "map_tiles" in {r["key"] for r in q["rows"]} and not public.seen
    S.agree(P.KEYS)
    t = time.monotonic()
    j = fetch()
    assert time.monotonic() - t < 5
    assert j.state == "done" and "Simpler" in j.note, (j.error, j.asked)
    assert j.kept.map.of("road") and j.kept.make().terrain
    assert "OpenMapTiles" in str(F.credits(scene()))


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
